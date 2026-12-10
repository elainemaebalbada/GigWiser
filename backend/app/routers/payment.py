
import logging
import secrets

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    HTTPException,
    Request,
    status,
)
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.dependencies import require_roles
from app.core.limiter import limiter
from app.database.session import get_db
from app.models.bid import Bid
from app.models.contract import Contract
from app.models.gig import Gig
from app.models.payment import Payment
from app.models.user import User
from app.schemas.payment import (
    PaymentCreate,
    PaymentResponse,
    FreelancerPaymentResponse,
)
from app.routers.xendit_payment_processor import (
    process_verified_payment_session,
)
from app.services.xendit import (
    XenditError,
    cancel_payment_session,
    create_payment_session,
    retrieve_payment_session,
)


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/payments",
    tags=["Payments"],
)


def _save_checkout_details(payment: Payment, checkout: dict, db: Session) -> Payment:
    payment.checkout_session_id = checkout["checkout_session_id"]
    payment.checkout_url = checkout["checkout_url"]
    payment.payment_reference = checkout["payment_reference"]
    payment.provider = "xendit"
    db.commit()
    db.refresh(payment)
    return payment


def _create_or_recover_checkout(payment: Payment, bid: Bid, db: Session) -> Payment:
    """Create a Xendit session and persist its identifiers for later recovery."""
    try:
        checkout = create_payment_session(
            payment_id=payment.id,
            bid_id=bid.id,
            amount=payment.amount,
            idempotency_key=payment.idempotency_key,
        )
    except XenditError as exc:
        logger.error(
            "Xendit checkout creation failed for GigWiser payment_id=%s: %s",
            payment.id,
            exc,
        )
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=(
                "Xendit checkout could not be confirmed. Check the backend "
                "terminal for the diagnostic status, then investigate before retrying."
            ),
        ) from exc

    expected_reference = f"GW-PAY-{payment.id}"

    if (
        checkout.get("payment_reference") != expected_reference
        or checkout.get("amount") != payment.amount
        or checkout.get("currency") != "PHP"
    ):
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Xendit returned a Payment Session that does not match this GigWiser payment.",
        )

    return _save_checkout_details(payment, checkout, db)


def _expire_payment_attempt(payment: Payment, bid: Bid, db: Session) -> None:
    """Record a provider-confirmed expired checkout attempt."""
    payment.status = "expired"

    if bid.status == "selected":
        bid.status = "payment_failed"

    db.commit()
    db.refresh(payment)


# CREATE OR RECOVER XENDIT PAYMENT SESSION
@router.post(
    "/",
    response_model=PaymentResponse,
    status_code=status.HTTP_201_CREATED,
)
@limiter.limit("3/minute")
def create_payment(
    payment_data: PaymentCreate,
    request: Request,
    current_user: User = Depends(require_roles("client")),
    db: Session = Depends(get_db),
):
    if not settings.xendit_secret_key:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Xendit is not configured yet.",
        )

    bid_reference = (
        db.query(Bid)
        .filter(Bid.id == payment_data.bid_id)
        .first()
    )

    if bid_reference is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Bid not found.",
        )

    # Lock the gig first. Payment creation and bid selection both use
    # this lock to serialize checkout and selection operations.
    gig = (
        db.query(Gig)
        .filter(Gig.id == bid_reference.gig_id)
        .with_for_update()
        .first()
    )

    if gig is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Gig not found.",
        )

    if gig.client_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not own this gig.",
        )

    if gig.status != "approved":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This gig is not available for payment.",
        )

    bid = (
        db.query(Bid)
        .filter(Bid.id == payment_data.bid_id)
        .with_for_update()
        .first()
    )

    if bid is None or bid.status != "selected":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This bid is not currently selected.",
        )

    existing_contract = (
        db.query(Contract)
        .filter(Contract.gig_id == gig.id)
        .first()
    )

    if existing_contract:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A contract already exists for this gig.",
        )

    payment_attempts = (
        db.query(Payment)
        .filter(Payment.bid_id == bid.id)
        .with_for_update()
        .order_by(Payment.created_at.desc(), Payment.id.desc())
        .all()
    )

    if any(payment.provider != "xendit" for payment in payment_attempts):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                "This bid has an existing payment attempt from a different "
                "provider. Resolve it before using Xendit."
            ),
        )

    if any(payment.status == "paid" for payment in payment_attempts):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This bid already has a successful payment.",
        )

    active_gig_payment = (
        db.query(Payment)
        .join(Bid, Payment.bid_id == Bid.id)
        .filter(
            Bid.gig_id == gig.id,
            Payment.status == "pending",
        )
        .with_for_update()
        .first()
    )

    if active_gig_payment and active_gig_payment.bid_id != bid.id:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                "Another bid already has a pending checkout for this gig. "
                "Resolve or expire that checkout before proceeding."
            ),
        )

    pending_payment = next(
        (
            payment
            for payment in payment_attempts
            if payment.status == "pending"
        ),
        None,
    )

    if pending_payment:
        if not pending_payment.checkout_session_id:
            return _create_or_recover_checkout(
                pending_payment,
                bid,
                db,
            )

        try:
            provider_session = retrieve_payment_session(
                pending_payment.checkout_session_id
            )
        except XenditError as exc:
            logger.error(
                "Unable to retrieve Xendit session for payment_id=%s: %s",
                pending_payment.id,
                exc,
            )
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Unable to verify the existing Xendit checkout session.",
            ) from exc

        if (
            provider_session.get("payment_reference")
            != f"GW-PAY-{pending_payment.id}"
            or provider_session.get("amount") != pending_payment.amount
            or provider_session.get("currency") != "PHP"
        ):
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="The existing Xendit session does not match this payment.",
            )

        if provider_session["status"] in {"EXPIRED", "CANCELED"}:
            _expire_payment_attempt(pending_payment, bid, db)

            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "The previous checkout session has expired. "
                    "You can select this bid again to start a new payment attempt."
                ),
            )

        if provider_session["status"] == "COMPLETED":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "Xendit reports that this checkout was completed. "
                    "Wait for webhook confirmation before proceeding."
                ),
            )

        if provider_session["status"] != "ACTIVE":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="The existing Xendit checkout session is unresolved.",
            )

        checkout_url = provider_session.get("checkout_url")

        if checkout_url:
            pending_payment.checkout_url = checkout_url
            db.commit()
            db.refresh(pending_payment)

        if not pending_payment.checkout_url:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="The active Xendit session does not have a checkout URL yet.",
            )

        return pending_payment

    if any(payment.status != "expired" for payment in payment_attempts):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A previous payment attempt has an unresolved status.",
        )

    new_payment = Payment(
        bid_id=bid.id,
        client_id=current_user.id,
        amount=bid.proposed_price,
        provider="xendit",
        idempotency_key=secrets.token_urlsafe(32),
        status="pending",
    )

    db.add(new_payment)
    db.commit()
    db.refresh(new_payment)

    return _create_or_recover_checkout(new_payment, bid, db)


# EXPLICITLY EXPIRE AN ABANDONED CHECKOUT SESSION
@router.post(
    "/{payment_id}/expire",
    response_model=PaymentResponse,
)
@limiter.limit("5/minute")
def expire_payment(
    payment_id: int,
    request: Request,
    current_user: User = Depends(require_roles("client")),
    db: Session = Depends(get_db),
):
    payment_reference = (
        db.query(Payment)
        .filter(Payment.id == payment_id)
        .first()
    )

    if payment_reference is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Payment not found.",
        )

    if payment_reference.client_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not own this payment.",
        )

    if payment_reference.provider != "xendit":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This payment was created with a different payment provider and cannot be managed through Xendit.",
        )

    if payment_reference.status == "expired":
        return payment_reference

    if payment_reference.status == "paid":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This payment has already been completed.",
        )

    if payment_reference.status != "pending":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Only pending checkout sessions can be expired.",
        )

    if not payment_reference.checkout_session_id:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="No Xendit Payment Session exists for this payment yet.",
        )

    try:
        provider_session = cancel_payment_session(
            payment_reference.checkout_session_id
        )
    except XenditError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Xendit could not confirm session cancellation. The bid remains reserved.",
        ) from exc

    if provider_session["status"] == "COMPLETED":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Xendit reports a completed payment. Wait for webhook confirmation.",
        )

    if provider_session["status"] not in {"EXPIRED", "CANCELED"}:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Xendit reports an active or unresolved session. The bid remains reserved.",
        )

    bid_reference = (
        db.query(Bid)
        .filter(Bid.id == payment_reference.bid_id)
        .first()
    )

    if bid_reference is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="The payment's associated bid could not be found.",
        )

    gig = (
        db.query(Gig)
        .filter(Gig.id == bid_reference.gig_id)
        .with_for_update()
        .first()
    )

    payment = (
        db.query(Payment)
        .filter(Payment.id == payment_id)
        .with_for_update()
        .first()
    )

    bid = (
        db.query(Bid)
        .filter(Bid.id == payment_reference.bid_id)
        .with_for_update()
        .first()
    )

    if payment is None or bid is None or gig is None:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="The payment records changed while expiration was being processed.",
        )

    if payment.client_id != current_user.id or gig.client_id != current_user.id:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not own this payment.",
        )

    if payment.status == "paid":
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="The payment was confirmed while expiration was being processed.",
        )

    if payment.status != "pending":
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="The payment is no longer pending.",
        )

    payment.status = "expired"

    if bid.status == "selected":
        bid.status = "payment_failed"

    db.commit()
    db.refresh(payment)

    return payment


# RECONCILE A CLIENT PAYMENT AGAINST XENDIT'S CURRENT SESSION STATE
@router.post("/{payment_id}/reconcile")
@limiter.limit("10/minute")
def reconcile_payment(
    payment_id: int,
    request: Request,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(require_roles("client")),
    db: Session = Depends(get_db),
):
    payment = (
        db.query(Payment)
        .filter(Payment.id == payment_id)
        .first()
    )

    if payment is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Payment not found.",
        )

    if payment.client_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not own this payment.",
        )

    if payment.provider != "xendit":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This payment cannot be reconciled through Xendit.",
        )

    if payment.status == "paid":
        return {
            "received": True,
            "processed": True,
            "payment_id": payment.id,
            "payment_status": payment.status,
            "contract_id": payment.contract_id,
            "message": "Payment was already confirmed.",
        }

    if payment.status == "expired":
        return {
            "received": True,
            "processed": True,
            "payment_id": payment.id,
            "payment_status": payment.status,
            "contract_id": payment.contract_id,
            "message": "This payment attempt has already expired.",
        }

    if payment.status != "pending":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This payment is not in a reconcilable state.",
        )

    if not payment.checkout_session_id:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This payment does not have a saved Xendit checkout session yet.",
        )

    try:
        provider_session = retrieve_payment_session(
            payment.checkout_session_id
        )
    except XenditError as exc:
        logger.error(
            "Unable to reconcile Xendit session for payment_id=%s: %s",
            payment.id,
            exc,
        )
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Unable to retrieve the current Xendit checkout status. Please try again.",
        ) from exc

    if (
        provider_session.get("checkout_session_id") != payment.checkout_session_id
        or provider_session.get("payment_reference") != payment.payment_reference
        or provider_session.get("amount") != payment.amount
        or provider_session.get("currency") != "PHP"
    ):
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="The Xendit checkout details do not match this GigWiser payment.",
        )

    provider_status = provider_session.get("status")

    if provider_status == "ACTIVE":
        return {
            "received": True,
            "processed": False,
            "payment_id": payment.id,
            "payment_status": "pending",
            "contract_id": payment.contract_id,
            "message": "The Xendit checkout session is still active.",
        }

    if provider_status == "COMPLETED":
        effective_event_type = "payment_session.completed"
    elif provider_status in {"EXPIRED", "CANCELED"}:
        effective_event_type = "payment_session.expired"
    else:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Xendit returned an unsupported checkout status.",
        )

    result = process_verified_payment_session(
        db=db,
        background_tasks=background_tasks,
        session_id=payment.checkout_session_id,
        event_type=effective_event_type,
        provider_session=provider_session,
    )

    db.refresh(payment)

    return {
        **result,
        "payment_status": payment.status,
        "contract_id": payment.contract_id,
    }


# GET CLIENT'S AND FREELANCER'S PAYMENTS
@router.get(
    "/my-payments",
    response_model=list[PaymentResponse | FreelancerPaymentResponse],
)
def get_my_payments(
    current_user: User = Depends(require_roles("client", "freelancer")),
    db: Session = Depends(get_db),
):
    if current_user.role == "client":
        payment_rows = (
            db.query(
                Payment,
                Gig.title.label("gig_title"),
                User.full_name.label("freelancer_name"),
            )
            .join(Bid, Payment.bid_id == Bid.id)
            .join(Gig, Gig.id == Bid.gig_id)
            .join(User, User.id == Bid.freelancer_id)
            .filter(Payment.client_id == current_user.id)
            .order_by(Payment.created_at.desc())
            .all()
        )

        return [
            PaymentResponse(
                **{
                    **PaymentResponse.model_validate(payment).model_dump(),
                    "gig_title": gig_title,
                    "freelancer_name": freelancer_name,
                }
            )
            for payment, gig_title, freelancer_name in payment_rows
        ]

    payments = (
        db.query(Payment)
        .join(Bid, Payment.bid_id == Bid.id)
        .filter(Bid.freelancer_id == current_user.id)
        .order_by(Payment.created_at.desc())
        .all()
    )

    return [
        FreelancerPaymentResponse.model_validate(payment)
        for payment in payments
    ]
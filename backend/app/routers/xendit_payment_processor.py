
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation

from fastapi import BackgroundTasks, HTTPException, status
from sqlalchemy.orm import Session

from app.models.bid import Bid
from app.models.contract import Contract
from app.models.contract_thread import ContractThread
from app.models.gig import Gig
from app.models.payment import Payment
from app.models.processed_webhook_event import ProcessedWebhookEvent
from app.models.user import User
from app.services.email import queue_email
from app.services.notifications import create_notification
from app.services.xendit import (
    XenditError,
    retrieve_payment,
)
from app.core.cache import clear_cache


def _event_key(event_type: str, session_id: str) -> str:
    return f"xendit:{event_type}:{session_id}"


def _already_processed(db: Session, event_key: str) -> bool:
    return (
        db.query(ProcessedWebhookEvent)
        .filter(
            ProcessedWebhookEvent.provider_event_id == event_key
        )
        .first()
        is not None
    )


def _record_event(
    db: Session,
    event_key: str,
    event_type: str,
) -> None:
    db.add(
        ProcessedWebhookEvent(
            provider="xendit",
            provider_event_id=event_key,
            event_type=event_type,
        )
    )


def process_verified_payment_session(
    *,
    db: Session,
    background_tasks: BackgroundTasks,
    session_id: str,
    event_type: str,
    provider_session: dict,
) -> dict:
    """
    Process a Payment Session after its identity and details have
    already been verified against Xendit's API.

    Both the Xendit webhook and the client reconciliation endpoint
    should call this function.
    """

    if event_type not in {
        "payment_session.completed",
        "payment_session.expired",
    }:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported Xendit Payment Session event.",
        )

    if (
        provider_session.get("checkout_session_id") != session_id
        or provider_session.get("currency") != "PHP"
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The verified Xendit Payment Session information is invalid.",
        )

    try:
        provider_amount = Decimal(
            str(provider_session.get("amount"))
        )
    except (InvalidOperation, TypeError, ValueError):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The verified Xendit Payment Session amount is invalid.",
        )

    if not provider_amount.is_finite() or provider_amount <= 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The verified Xendit Payment Session amount is invalid.",
        )

    event_key = _event_key(event_type, session_id)

    if _already_processed(db, event_key):
        return {
            "received": True,
            "processed": True,
            "message": "Payment Session event was already processed.",
        }

    payment_reference = (
        db.query(Payment)
        .filter(
            Payment.checkout_session_id == session_id,
            Payment.provider == "xendit",
        )
        .first()
    )

    if payment_reference is None:
        return {
            "received": True,
            "processed": False,
            "message": "No matching GigWiser payment was found.",
        }

    if (
        payment_reference.payment_reference
        != provider_session.get("payment_reference")
        or payment_reference.amount != provider_amount
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The verified Xendit session does not match the GigWiser payment record.",
        )

    bid_reference = (
        db.query(Bid)
        .filter(Bid.id == payment_reference.bid_id)
        .first()
    )

    if bid_reference is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The payment's associated bid could not be found.",
        )

    # Always lock the gig first to serialize payment confirmation
    # for different bids belonging to the same gig.
    gig = (
        db.query(Gig)
        .filter(Gig.id == bid_reference.gig_id)
        .with_for_update()
        .first()
    )

    if gig is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The payment's associated gig could not be found.",
        )

    bid = (
        db.query(Bid)
        .filter(Bid.id == payment_reference.bid_id)
        .with_for_update()
        .first()
    )

    payment = (
        db.query(Payment)
        .filter(Payment.id == payment_reference.id)
        .with_for_update()
        .first()
    )

    if bid is None or payment is None:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="The associated payment or bid was not found.",
        )

    # Recheck event idempotency after acquiring the locks.
    if _already_processed(db, event_key):
        db.rollback()
        return {
            "received": True,
            "processed": True,
            "message": "Payment Session event was already processed.",
        }

    if (
        payment.provider != "xendit"
        or payment.checkout_session_id != session_id
        or payment.payment_reference
        != provider_session.get("payment_reference")
        or payment.bid_id != bid.id
        or payment.client_id != gig.client_id
        or payment.amount != provider_amount
    ):
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Payment information does not match.",
        )

    session_status = provider_session.get("status")

    # Handle expired or canceled Payment Sessions.
    if session_status in {"EXPIRED", "CANCELED"}:
        if payment.status == "paid":
            _record_event(db, event_key, event_type)
            db.commit()

            return {
                "received": True,
                "processed": True,
                "payment_id": payment.id,
                "message": "Payment was already confirmed; expiry event ignored.",
            }

        if payment.status == "pending":
            payment.status = "expired"

            another_pending_attempt = (
                db.query(Payment)
                .filter(
                    Payment.bid_id == bid.id,
                    Payment.id != payment.id,
                    Payment.status == "pending",
                )
                .first()
            )

            if (
                bid.status == "selected"
                and another_pending_attempt is None
            ):
                bid.status = "payment_failed"

        elif payment.status != "expired":
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="The payment is not in a state that can be expired.",
            )

        _record_event(db, event_key, event_type)

        try:
            db.commit()
        except Exception:
            db.rollback()
            raise

        clear_cache("approved_gigs_with_client_profile")

        return {
            "received": True,
            "processed": True,
            "payment_id": payment.id,
            "message": "Xendit Payment Session is no longer payable.",
        }

    # An active or otherwise non-final session must not be confirmed.
    if session_status != "COMPLETED":
        return {
            "received": True,
            "processed": False,
            "payment_id": payment.id,
            "message": "The verified Payment Session is not in a final state yet.",
        }

    provider_payment_id = provider_session.get(
        "provider_payment_id"
    )

    if (
        not isinstance(provider_payment_id, str)
        or not provider_payment_id
    ):
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Xendit has not returned the completed payment ID yet.",
        )

    # Verify the underlying Xendit Payment independently.
    try:
        provider_payment = retrieve_payment(provider_payment_id)
    except XenditError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Unable to verify the underlying Xendit payment.",
        ) from exc

    if (
        provider_payment.get("payment_id") != provider_payment_id
        or provider_payment.get("status") != "SUCCEEDED"
        or provider_payment.get("reference_id")
        != payment.payment_reference
        or provider_payment.get("request_amount") != payment.amount
        or provider_payment.get("currency") != "PHP"
    ):
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="The underlying Xendit payment is not verified as successful or does not match this GigWiser payment.",
        )

    # An already-paid payment must be linked to the same provider payment.
    if payment.status == "paid":
        if payment.provider_payment_id != provider_payment_id:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="This GigWiser payment is already linked to a different Xendit payment.",
            )

        _record_event(db, event_key, event_type)

        try:
            db.commit()
        except Exception:
            db.rollback()
            raise

        clear_cache("approved_gigs_with_client_profile")

        return {
            "received": True,
            "processed": True,
            "payment_id": payment.id,
            "message": "Payment was already confirmed.",
        }

    if payment.status != "pending":
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This payment is not in a payable state.",
        )

    if bid.status != "selected":
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="The associated bid is no longer selected.",
        )

    if gig.status != "approved":
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="The gig is no longer available.",
        )

    duplicate_provider_payment = (
        db.query(Payment)
        .filter(
            Payment.provider_payment_id == provider_payment_id,
            Payment.id != payment.id,
        )
        .first()
    )

    if duplicate_provider_payment:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This Xendit payment is already registered to another GigWiser payment.",
        )

    # Reuse an existing contract for this gig only if it belongs
    # to the same selected bid.
    existing_contract = (
        db.query(Contract)
        .filter(Contract.gig_id == gig.id)
        .first()
    )

    if existing_contract:
        if existing_contract.bid_id != bid.id:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="A different contract already exists for this gig.",
            )

        contract = existing_contract

    else:
        contract = Contract(
            gig_id=gig.id,
            bid_id=bid.id,
            client_id=gig.client_id,
            freelancer_id=bid.freelancer_id,
            agreed_amount=bid.proposed_price,
            status="funded",
        )
        db.add(contract)
        db.flush()

    # Reuse the contract's existing thread if it already exists.
    existing_thread = (
        db.query(ContractThread)
        .filter(
            ContractThread.contract_id == contract.id
        )
        .first()
    )

    if existing_thread is None:
        db.add(
            ContractThread(
                contract_id=contract.id
            )
        )

    # Confirm the payment and update the associated records.
    payment.contract_id = contract.id
    payment.provider_payment_id = provider_payment_id
    payment.status = "paid"
    payment.paid_at = datetime.now(timezone.utc)

    bid.status = "accepted"

    remaining_bids = (
        db.query(Bid)
        .filter(
            Bid.gig_id == gig.id,
            Bid.id != bid.id,
            Bid.status == "pending",
        )
        .with_for_update()
        .all()
    )

    for remaining_bid in remaining_bids:
        remaining_bid.status = "rejected"

        create_notification(
            db=db,
            user_id=remaining_bid.freelancer_id,
            title="Bid Not Selected",
            message=(
                f'Your bid for "{gig.title}" was not selected '
                "because another freelancer was chosen and the "
                "client's payment was confirmed."
            ),
            notification_type="bid_rejected",
            related_type="bid",
            related_id=remaining_bid.id,
        )

    gig.status = "in_progress"

    create_notification(
        db=db,
        user_id=contract.client_id,
        title="Payment Confirmed",
        message=(
            f'Your payment for "{gig.title}" has been successfully '
            f"confirmed. Contract #{contract.id} is now funded."
        ),
        notification_type="payment_confirmed",
        related_type="payment",
        related_id=payment.id,
    )

    create_notification(
        db=db,
        user_id=contract.freelancer_id,
        title="Bid Accepted - Contract Funded",
        message=(
            f'Your bid for "{gig.title}" has been accepted. '
            f"Contract #{contract.id} is now funded. "
            "You may begin working on the contract."
        ),
        notification_type="contract_funded",
        related_type="contract",
        related_id=contract.id,
    )

    # The event and all payment-related database changes are committed
    # in the same transaction.
    _record_event(db, event_key, event_type)

    try:
        db.commit()
    except Exception:
        db.rollback()
        raise
    
    clear_cache("approved_gigs_with_client_profile")

    client = (
        db.query(User)
        .filter(User.id == contract.client_id)
        .first()
    )

    freelancer = (
        db.query(User)
        .filter(User.id == contract.freelancer_id)
        .first()
    )

    if client:
        queue_email(
            background_tasks,
            client.email,
            "Payment Confirmed - GigWiser",
            f"""Hello {client.full_name},

Your payment has been successfully confirmed.

Gig: {gig.title}
Contract ID: {contract.id}
Amount: PHP {contract.agreed_amount:,.2f}
Status: Funded

Your contract is now active.

Thank you,
GigWiser Team
""",
        )

    if freelancer:
        queue_email(
            background_tasks,
            freelancer.email,
            "Your Gig Has Been Funded - GigWiser",
            f"""Hello {freelancer.full_name},

The client has successfully paid for your gig.

Gig: {gig.title}
Contract ID: {contract.id}
Agreed Amount: PHP {contract.agreed_amount:,.2f}
Status: Funded

You may now begin working on the contract.

Thank you,
GigWiser Team
""",
        )

    return {
        "received": True,
        "processed": True,
        "event_type": event_type,
        "payment_id": payment.id,
        "contract_id": contract.id,
        "message": "Payment confirmed and contract funded.",
    }
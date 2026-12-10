import json
from decimal import Decimal, InvalidOperation

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    Header,
    HTTPException,
    Request,
    status,
)
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.routers.xendit_payment_processor import (
    process_verified_payment_session,
)
from app.services.xendit import (
    XenditError,
    retrieve_payment_session,
    verify_webhook_token,
)


router = APIRouter(
    prefix="/api/webhooks",
    tags=["Xendit Webhooks"],
)


def _parse_amount(value: object) -> Decimal:
    if isinstance(value, bool) or value is None:
        raise ValueError("Invalid amount.")

    try:
        amount = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise ValueError("Invalid amount.") from exc

    if not amount.is_finite() or amount <= 0:
        raise ValueError("Invalid amount.")

    return amount


@router.post("/xendit")
async def handle_xendit_webhook(
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    callback_token: str | None = Header(
        default=None,
        alias="x-callback-token",
    ),
):
    # Authenticate the webhook before parsing or acting on its contents.
    if not verify_webhook_token(callback_token):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid Xendit webhook token.",
        )

    try:
        event = json.loads(await request.body())
    except (ValueError, TypeError):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid webhook payload.",
        )

    if not isinstance(event, dict):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid webhook payload.",
        )

    event_type = event.get("event")

    if event_type == "ping":
        return {
            "received": True,
            "message": "Xendit webhook endpoint is reachable.",
        }

    if event_type not in {
        "payment_session.completed",
        "payment_session.expired",
    }:
        return {
            "received": True,
            "processed": False,
            "message": "Event ignored.",
        }

    event_data = event.get("data")
    if not isinstance(event_data, dict):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid Payment Session event data.",
        )

    event_reference = event_data.get("reference_id")
    event_currency = event_data.get("currency")
    event_country = event_data.get("country")
    event_session_type = event_data.get("session_type")

    # Xendit's dashboard Test and Save notification is a fixture, not a
    # real GigWiser checkout. Acknowledge it without touching payment data.
    if (
        event_reference == "test_session"
        and event_currency == "IDR"
        and event_country == "ID"
        and event_session_type == "SAVE"
    ):
        return {
            "received": True,
            "processed": False,
            "message": (
                "Xendit dashboard test notification acknowledged. "
                "No payment records were changed."
            ),
        }

    session_id = (
        event_data.get("payment_session_id")
        or event_data.get("id")
    )

    try:
        event_amount = _parse_amount(event_data.get("amount"))
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid Payment Session amount.",
        )

    if (
        not isinstance(session_id, str)
        or not session_id
        or not isinstance(event_reference, str)
        or not event_reference
        or event_currency != "PHP"
        or event_country != "PH"
        or event_session_type != "PAY"
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid Payment Session information.",
        )

    # The webhook body is only a notification. Retrieve the current session
    # directly from Xendit before passing it to the shared processor.
    try:
        provider_session = retrieve_payment_session(session_id)
    except XenditError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=(
                "Unable to verify the Xendit Payment Session. "
                "Xendit may retry this webhook."
            ),
        ) from exc

    if (
        provider_session.get("checkout_session_id") != session_id
        or provider_session.get("payment_reference") != event_reference
        or provider_session.get("amount") != event_amount
        or provider_session.get("currency") != "PHP"
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "Webhook information does not match the verified "
                "Xendit Payment Session."
            ),
        )

    # Use the provider's current state rather than trusting the webhook event
    # name. This makes delayed/out-of-order notifications idempotent.
    provider_status = provider_session.get("status")

    if provider_status == "COMPLETED":
        effective_event_type = "payment_session.completed"
    elif provider_status in {"EXPIRED", "CANCELED"}:
        effective_event_type = "payment_session.expired"
    else:
        effective_event_type = event_type

    return process_verified_payment_session(
        db=db,
        background_tasks=background_tasks,
        session_id=session_id,
        event_type=effective_event_type,
        provider_session=provider_session,
    )

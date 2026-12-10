"""Xendit Payment Sessions API client for GigWiser."""

from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from urllib.parse import parse_qsl, urlencode, urlparse
import hmac

import httpx

from app.core.config import settings


class XenditError(Exception):
    """Raised when a Xendit Payment Sessions operation fails."""


def _base_url() -> str:
    base_url = settings.xendit_api_url.rstrip("/")
    if not base_url.startswith("https://"):
        raise XenditError("Xendit API URL must use HTTPS.")
    return base_url


def _require_secret_key() -> str:
    secret_key = settings.xendit_secret_key
    if not secret_key:
        raise XenditError("Xendit Secret Key is not configured.")
    return secret_key


def _validate_return_url(value: str | None, setting_name: str) -> str:
    if not value:
        raise XenditError(f"{setting_name} is not configured.")

    parsed = urlparse(value)
    if parsed.scheme != "https" or not parsed.netloc:
        raise XenditError(f"{setting_name} must be a valid HTTPS URL.")
    return value


def _add_payment_id_to_return_url(url: str, payment_id: int) -> str:
    parsed = urlparse(url)

    query = [
        (key, value)
        for key, value in parse_qsl(
            parsed.query,
            keep_blank_values=True,
        )
        if key != "payment_id"
    ]

    query.append(("payment_id", str(payment_id)))

    return parsed._replace(
        query=urlencode(query)
    ).geturl()


def _decimal_amount(value: object) -> Decimal:
    try:
        amount = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise XenditError("Xendit returned an invalid payment amount.") from exc

    if not amount.is_finite():
        raise XenditError("Xendit returned an invalid payment amount.")
    return amount


def _normalize_session(data: object) -> dict:
    if not isinstance(data, dict):
        raise XenditError("Xendit returned an invalid Payment Session response.")

    session_id = data.get("payment_session_id")
    status = data.get("status")
    reference_id = data.get("reference_id")
    amount_value = data.get("amount")
    currency = data.get("currency")
    checkout_url = data.get("payment_link_url")

    if not isinstance(session_id, str) or not session_id:
        raise XenditError("Xendit returned an invalid Payment Session ID.")
    if status not in {"ACTIVE", "COMPLETED", "EXPIRED", "CANCELED"}:
        raise XenditError("Xendit returned an unknown Payment Session status.")
    if not isinstance(reference_id, str) or not reference_id:
        raise XenditError("Xendit returned an invalid payment reference.")
    if currency != "PHP":
        raise XenditError("Xendit returned an unexpected payment currency.")
    if data.get("session_type") != "PAY":
        raise XenditError("Xendit returned an unexpected session type.")
    if data.get("country") != "PH":
        raise XenditError("Xendit returned an unexpected payment country.")
    if data.get("mode") != "PAYMENT_LINK":
        raise XenditError("Xendit returned an unexpected checkout mode.")

    amount = _decimal_amount(amount_value)

    if checkout_url is not None:
        if not isinstance(checkout_url, str):
            raise XenditError("Xendit returned an invalid checkout URL.")

        parsed_url = urlparse(checkout_url)
        allowed_hosts = {
            "checkout.xendit.co",
            "checkout-staging.xendit.co",
            "xen.to",
            "dev.xen.to",
        }

        if parsed_url.scheme != "https" or parsed_url.hostname not in allowed_hosts:
            raise XenditError("Xendit returned an untrusted checkout URL.")

    payment_id = data.get("payment_id")
    if payment_id is not None and not isinstance(payment_id, str):
        raise XenditError("Xendit returned an invalid payment ID.")

    return {
        "checkout_session_id": session_id,
        "checkout_url": checkout_url,
        "payment_reference": reference_id,
        "status": status,
        "amount": amount,
        "currency": currency,
        "provider_payment_id": payment_id,
        "payment_request_id": data.get("payment_request_id"),
        "reference_id": reference_id,
    }


def _safe_error_details(response: httpx.Response) -> str:
    """Extract useful error information without exposing request credentials."""
    try:
        error_data = response.json()
    except ValueError:
        return "No JSON error details were provided."

    if not isinstance(error_data, dict):
        return "The provider returned an unrecognized error format."

    safe_details = {}

    for key in ("error_code", "message", "errors"):
        if key in error_data:
            safe_details[key] = error_data[key]

    if not safe_details:
        return "No recognized error details were provided."

    return str(safe_details)


def _request(method: str, endpoint: str, *, json_body: dict | None = None) -> dict:
    secret_key = _require_secret_key()
    url = f"{_base_url()}{endpoint}"

    try:
        response = httpx.request(
            method,
            url,
            auth=(secret_key, ""),
            headers={"Content-Type": "application/json"},
            json=json_body,
            timeout=30.0,
        )
        response.raise_for_status()

    except httpx.TimeoutException as exc:
        raise XenditError(
            "Xendit request timed out. Check the session status before retrying."
        ) from exc

    except httpx.HTTPStatusError as exc:
        details = _safe_error_details(exc.response)
        raise XenditError(
            f"Xendit rejected the request (HTTP {exc.response.status_code}). "
            f"Details: {details}"
        ) from exc

    except httpx.RequestError as exc:
        raise XenditError("Unable to connect to Xendit.") from exc

    try:
        data = response.json()
    except ValueError as exc:
        raise XenditError("Xendit returned an invalid JSON response.") from exc

    return _normalize_session(data)


def create_payment_session(
    *,
    payment_id: int,
    bid_id: int,
    amount: Decimal,
    idempotency_key: str | None = None,
) -> dict:
    """Create a hosted Xendit Payment Session for a GigWiser payment.

    Decimal is retained internally and converted to a JSON number
    at the HTTP boundary.
    """
    _require_secret_key()

    if payment_id <= 0 or bid_id <= 0:
        raise XenditError("Payment ID and bid ID must be positive integers.")

    if not isinstance(amount, Decimal) or not amount.is_finite():
        raise XenditError("Payment amount must be a valid Decimal value.")

    normalized_amount = amount.quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP,
    )

    if normalized_amount <= 0 or normalized_amount != amount:
        raise XenditError(
            "Payment amount must be greater than zero and have at most two decimal places."
        )

    success_url = _add_payment_id_to_return_url(
        _validate_return_url(
            settings.xendit_success_return_url,
            "Xendit success return URL",
        ),
        payment_id,
    )

    cancel_url = _add_payment_id_to_return_url(
        _validate_return_url(
            settings.xendit_cancel_return_url,
            "Xendit cancel return URL",
        ),
        payment_id,
    )

    reference_id = f"GW-PAY-{payment_id}"

    payload = {
        "reference_id": reference_id,
        "session_type": "PAY",
        "mode": "PAYMENT_LINK",
        "amount": float(normalized_amount),
        "currency": "PHP",
        "country": "PH",
        "capture_method": "AUTOMATIC",
        "description": f"GigWiser gig payment for Bid #{bid_id}",
        "success_return_url": success_url,
        "cancel_return_url": cancel_url,
        "metadata": {
            "payment_id": str(payment_id),
            "bid_id": str(bid_id),
            "platform": "GigWiser",
        },
    }

    # The local idempotency key is retained by GigWiser.
    # It is not sent as an Xendit idempotency header.
    return _request("POST", "/sessions", json_body=payload)


def retrieve_payment_session(payment_session_id: str) -> dict:
    """Retrieve the latest authoritative state of a Xendit Payment Session."""
    if not payment_session_id or "/" in payment_session_id:
        raise XenditError("A valid Payment Session ID is required.")

    return _request("GET", f"/sessions/{payment_session_id}")


def cancel_payment_session(payment_session_id: str) -> dict:
    """Cancel an active session; retrieve its state if cancellation is rejected."""
    if not payment_session_id or "/" in payment_session_id:
        raise XenditError("A valid Payment Session ID is required.")

    try:
        return _request("POST", f"/sessions/{payment_session_id}/cancel")

    except XenditError:
        # Retrieve the current state before changing local payment status.
        return retrieve_payment_session(payment_session_id)


def verify_webhook_token(callback_token: str | None) -> bool:
    """Constant-time comparison of Xendit's x-callback-token header."""
    expected_token = settings.xendit_callback_token

    if not expected_token or not callback_token:
        return False

    return hmac.compare_digest(expected_token, callback_token)


def retrieve_payment(payment_id: str) -> dict:
    """Retrieve the underlying Xendit Payment object and normalize key fields."""
    if not isinstance(payment_id, str) or not payment_id or "/" in payment_id:
        raise XenditError("A valid Xendit Payment ID is required.")

    secret_key = _require_secret_key()
    url = f"{_base_url()}/v3/payments/{payment_id}"

    try:
        response = httpx.get(
            url,
            auth=(secret_key, ""),
            headers={
                "Content-Type": "application/json",
                "api-version": "2024-11-11",
            },
            timeout=30.0,
        )
        response.raise_for_status()

    except httpx.TimeoutException as exc:
        raise XenditError("Xendit payment verification timed out.") from exc

    except httpx.HTTPStatusError as exc:
        details = _safe_error_details(exc.response)
        raise XenditError(
            f"Xendit rejected the payment lookup "
            f"(HTTP {exc.response.status_code}). Details: {details}"
        ) from exc

    except httpx.RequestError as exc:
        raise XenditError(
            "Unable to connect to Xendit for payment verification."
        ) from exc

    try:
        data = response.json()
    except ValueError as exc:
        raise XenditError("Xendit returned an invalid payment response.") from exc

    if not isinstance(data, dict):
        raise XenditError("Xendit returned an invalid payment response.")

    returned_id = data.get("payment_id")
    reference_id = data.get("reference_id")
    payment_status = data.get("status")
    currency = data.get("currency")
    request_amount = data.get("request_amount")

    if not isinstance(returned_id, str) or not returned_id:
        raise XenditError("Xendit returned an invalid payment ID.")

    if not isinstance(reference_id, str) or not reference_id:
        raise XenditError("Xendit returned an invalid payment reference.")

    if payment_status not in {
        "AUTHORIZED",
        "CANCELED",
        "SUCCEEDED",
        "FAILED",
        "EXPIRED",
        "PENDING",
    }:
        raise XenditError("Xendit returned an unknown payment status.")

    if currency != "PHP":
        raise XenditError("Xendit returned an unexpected payment currency.")

    amount = _decimal_amount(request_amount)

    return {
        "payment_id": returned_id,
        "reference_id": reference_id,
        "status": payment_status,
        "request_amount": amount,
        "currency": currency,
    }
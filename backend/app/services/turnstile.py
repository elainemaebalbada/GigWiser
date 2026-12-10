
import httpx

from fastapi import HTTPException, status

from app.core.config import settings


TURNSTILE_VERIFY_URL = (
    "https://challenges.cloudflare.com/turnstile/v0/siteverify"
)


def verify_turnstile_token(
    token: str,
    remote_ip: str | None = None,
) -> None:
    """
    Verify a Cloudflare Turnstile token through the Siteverify API.
    """

    if not settings.turnstile_secret_key:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="CAPTCHA verification is not configured.",
        )

    token = token.strip()

    if not token:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please complete the CAPTCHA verification.",
        )

    payload = {
        "secret": settings.turnstile_secret_key,
        "response": token,
    }

    if remote_ip:
        payload["remoteip"] = remote_ip

    try:
        with httpx.Client(timeout=5.0) as client:
            response = client.post(
                TURNSTILE_VERIFY_URL,
                json=payload,
            )

            response.raise_for_status()
            result = response.json()

    except (httpx.HTTPError, ValueError):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="CAPTCHA verification service is currently unavailable.",
        )

    # Ensure Cloudflare returned a valid JSON object.
    if not isinstance(result, dict):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="CAPTCHA verification service returned an invalid response.",
        )

    # Only accept an explicit successful verification.
    if result.get("success") is not True:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="CAPTCHA verification failed. Please try again.",
        )

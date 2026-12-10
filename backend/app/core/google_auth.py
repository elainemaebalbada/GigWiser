import logging

from google.oauth2 import id_token
from google.auth.transport import requests

from app.core.config import settings


logger = logging.getLogger(__name__)


def verify_google_token(credential: str) -> dict:
    try:
        id_info = id_token.verify_oauth2_token(
            credential,
            requests.Request(),
            settings.google_client_id
        )

    except ValueError as exc:
        logger.warning(
            "Google ID token verification failed (%s): %s",
            type(exc).__name__,
            exc
        )
        raise ValueError(
            "Invalid or expired Google credential."
        ) from exc

    if not id_info.get("email_verified"):
        raise ValueError("Google email is not verified.")

    if not id_info.get("sub"):
        raise ValueError("Google account ID is missing.")

    if not id_info.get("email"):
        raise ValueError("Google email is missing.")

    if not id_info.get("name"):
        raise ValueError("Google account name is missing.")

    return id_info


import logging
from urllib.parse import quote, urlsplit

import httpx

from app.core.config import settings


logger = logging.getLogger(__name__)

MAX_SIGNED_URL_EXPIRATION = 3600


class StorageConfigurationError(RuntimeError):
    """Raised when Supabase Storage settings are missing or invalid."""


def _validate_storage_config(bucket: str) -> str:
    """Validate required Supabase Storage settings before making a request."""

    supabase_url = (settings.supabase_url or "").strip()
    service_role_key = (settings.supabase_service_role_key or "").strip()
    bucket_name = (bucket or "").strip()

    if not supabase_url:
        raise StorageConfigurationError(
            "Supabase Storage is not configured: SUPABASE_URL is missing or invalid."
        )

    try:
        parsed_url = urlsplit(supabase_url)
        _ = parsed_url.port
    except ValueError as exc:
        raise StorageConfigurationError(
            "Supabase Storage is not configured: SUPABASE_URL is invalid."
        ) from exc

    if (
        parsed_url.scheme.lower() != "https"
        or not parsed_url.hostname
        or parsed_url.username is not None
        or parsed_url.password is not None
        or parsed_url.query
        or parsed_url.fragment
        or parsed_url.path not in ("", "/")
    ):
        raise StorageConfigurationError(
            "Supabase Storage is not configured: SUPABASE_URL must be a valid HTTPS URL."
        )

    if not service_role_key:
        raise StorageConfigurationError(
            "Supabase Storage is not configured: SUPABASE_SERVICE_ROLE_KEY is missing."
        )

    if (
        not bucket_name
        or "/" in bucket_name
        or "\\" in bucket_name
        or bucket_name in (".", "..")
    ):
        raise StorageConfigurationError(
            "Supabase Storage bucket name is missing or invalid."
        )

    return supabase_url.rstrip("/")


def _validate_storage_path(storage_path: str) -> str:
    """Validate a relative Supabase Storage object path."""

    if not isinstance(storage_path, str):
        raise ValueError("Storage path must be a string.")

    path = storage_path.strip()

    if (
        not path
        or path.startswith("/")
        or "\\" in path
        or "\x00" in path
    ):
        raise ValueError("Storage path is invalid.")

    path_segments = path.split("/")

    if any(segment in ("", ".", "..") for segment in path_segments):
        raise ValueError("Storage path contains an invalid path segment.")

    return path


def _get_headers(content_type: str = "application/json") -> dict:
    service_role_key = settings.supabase_service_role_key.strip()

    return {
        "apikey": service_role_key,
        "Authorization": f"Bearer {service_role_key}",
        "Content-Type": content_type,
    }


def _build_object_url(
    supabase_url: str,
    bucket: str,
    storage_path: str,
) -> str:
    """Build a safely encoded Supabase Storage object URL."""

    encoded_bucket = quote(bucket, safe="")
    encoded_path = quote(storage_path, safe="/")

    return (
        f"{supabase_url}/storage/v1/object/"
        f"{encoded_bucket}/{encoded_path}"
    )


def _check_response(operation: str, response: httpx.Response) -> None:
    """Check a Supabase response without exposing its body to API callers."""

    if not response.is_success:
        logger.error(
            "Supabase Storage %s failed with HTTP %s.",
            operation,
            response.status_code,
        )

        raise RuntimeError(
            f"Supabase Storage {operation} failed "
            f"(HTTP {response.status_code})."
        )


def _handle_request_error(
    operation: str,
    exc: httpx.RequestError,
) -> None:
    """Log a storage network error and raise a safe exception."""

    logger.error(
        "Supabase Storage %s request failed: %s",
        operation,
        type(exc).__name__,
    )

    raise RuntimeError(
        f"Unable to complete Supabase Storage {operation} request."
    ) from exc


def upload_file(
    bucket: str,
    storage_path: str,
    file_content: bytes,
    content_type: str,
) -> str:
    """Upload a file to a public Supabase Storage bucket."""

    supabase_url = _validate_storage_config(bucket)
    storage_path = _validate_storage_path(storage_path)

    url = _build_object_url(
        supabase_url,
        bucket.strip(),
        storage_path,
    )

    headers = _get_headers(content_type)
    headers["x-upsert"] = "false"

    try:
        response = httpx.post(
            url,
            headers=headers,
            content=file_content,
            timeout=30.0,
        )
    except httpx.RequestError as exc:
        _handle_request_error("upload", exc)

    _check_response("upload", response)

    return (
        f"{supabase_url}/storage/v1/object/public/"
        f"{quote(bucket.strip(), safe='')}/"
        f"{quote(storage_path, safe='/')}"
    )


def upload_private_file(
    bucket: str,
    storage_path: str,
    file_content: bytes,
    content_type: str,
) -> None:
    """Upload a file to a private Supabase Storage bucket."""

    supabase_url = _validate_storage_config(bucket)
    storage_path = _validate_storage_path(storage_path)

    url = _build_object_url(
        supabase_url,
        bucket.strip(),
        storage_path,
    )

    headers = _get_headers(content_type)
    headers["x-upsert"] = "false"

    try:
        response = httpx.post(
            url,
            headers=headers,
            content=file_content,
            timeout=30.0,
        )
    except httpx.RequestError as exc:
        _handle_request_error("private upload", exc)

    _check_response("private upload", response)


def create_signed_url(
    bucket: str,
    storage_path: str,
    expires_in: int = 300,
) -> str:
    """Create a temporary signed URL for a private Supabase Storage file."""

    if (
        not isinstance(expires_in, int)
        or isinstance(expires_in, bool)
        or not 1 <= expires_in <= MAX_SIGNED_URL_EXPIRATION
    ):
        raise ValueError(
            "Signed URL expiration must be between 1 and 3600 seconds."
        )

    supabase_url = _validate_storage_config(bucket)
    storage_path = _validate_storage_path(storage_path)

    url = (
        f"{supabase_url}/storage/v1/object/sign/"
        f"{quote(bucket.strip(), safe='')}/"
        f"{quote(storage_path, safe='/')}"
    )

    try:
        response = httpx.post(
            url,
            headers=_get_headers(),
            json={"expiresIn": expires_in},
            timeout=30.0,
        )
    except httpx.RequestError as exc:
        _handle_request_error("signed URL creation", exc)

    _check_response("signed URL creation", response)

    try:
        signed_path = response.json().get("signedURL")
    except (ValueError, AttributeError) as exc:
        raise RuntimeError(
            "Supabase returned an invalid signed URL response."
        ) from exc

    if not isinstance(signed_path, str) or not signed_path:
        raise RuntimeError("Supabase did not return a signed URL.")

    if signed_path.startswith(("http://", "https://")):
        try:
            parsed_signed_url = urlsplit(signed_path)
            _ = parsed_signed_url.port
        except ValueError as exc:
            raise RuntimeError(
                "Supabase returned an invalid signed URL."
            ) from exc

        try:
            parsed_base_url = urlsplit(supabase_url)
            _ = parsed_base_url.port
        except ValueError as exc:
            raise RuntimeError(
                "The configured Supabase URL is invalid."
            ) from exc

        if (
            parsed_signed_url.scheme.lower() != "https"
            or not parsed_signed_url.hostname
            or parsed_signed_url.username is not None
            or parsed_signed_url.password is not None
            or parsed_signed_url.hostname.lower()
            != parsed_base_url.hostname.lower()
            or parsed_signed_url.port != parsed_base_url.port
            or parsed_signed_url.fragment
        ):
            raise RuntimeError(
                "Supabase returned a signed URL outside the configured host."
            )

        return signed_path

    if (
        not signed_path.startswith("/")
        or signed_path.startswith("//")
        or "\\" in signed_path
    ):
        raise RuntimeError("Supabase returned an invalid relative signed URL.")

    if signed_path.startswith("/storage/v1/"):
        return f"{supabase_url}{signed_path}"

    if signed_path.startswith("/object/"):
        return f"{supabase_url}/storage/v1{signed_path}"

    raise RuntimeError("Supabase returned an unexpected signed URL path.")


def delete_file(bucket: str, storage_path: str) -> None:
    """Delete a file from Supabase Storage."""

    supabase_url = _validate_storage_config(bucket)
    storage_path = _validate_storage_path(storage_path)

    url = (
        f"{supabase_url}/storage/v1/object/"
        f"{quote(bucket.strip(), safe='')}"
    )

    try:
        response = httpx.request(
            "DELETE",
            url,
            headers=_get_headers(),
            json={"prefixes": [storage_path]},
            timeout=30.0,
        )
    except httpx.RequestError as exc:
        _handle_request_error("deletion", exc)

    _check_response("deletion", response)

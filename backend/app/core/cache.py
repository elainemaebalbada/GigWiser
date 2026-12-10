
import time
from copy import deepcopy
from threading import Lock
from typing import Any


_cache: dict[str, dict[str, Any]] = {}
_cache_lock = Lock()


def get_cache(key: str) -> Any | None:
    """
    Retrieve a cached value if it exists and has not expired.
    """

    with _cache_lock:
        cached_item = _cache.get(key)

        if cached_item is None:
            return None

        if time.monotonic() >= cached_item["expires_at"]:
            del _cache[key]
            return None

        return deepcopy(cached_item["value"])


def set_cache(
    key: str,
    value: Any,
    ttl_seconds: int = 60,
) -> None:
    """
    Store a value in the cache with an expiration time.
    """

    with _cache_lock:
        _cache[key] = {
            "value": deepcopy(value),
            "expires_at": time.monotonic() + ttl_seconds,
        }


def clear_cache(key: str | None = None) -> None:
    """
    Clear one cached entry or the entire cache.
    """

    with _cache_lock:
        if key is None:
            _cache.clear()
        else:
            _cache.pop(key, None)

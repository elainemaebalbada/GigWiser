
from slowapi import Limiter
from slowapi.util import get_remote_address


# Shared rate limiter for all API routers.
# Requests are identified by their client IP address.
limiter = Limiter(
    key_func=get_remote_address,
    default_limits=[],
)
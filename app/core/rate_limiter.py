from slowapi import Limiter
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from fastapi import Request
from fastapi.responses import JSONResponse
from app.config import get_settings
import uuid

TESTING = False

settings = get_settings()


def get_rate_limit_key(request: Request) -> str:
    if TESTING:
        return str(uuid.uuid4())
    return get_remote_address(request)

limiter = Limiter(key_func=get_rate_limit_key)


async def rate_limit_exceeded_handler(
    request: Request,
    exc: RateLimitExceeded
) -> JSONResponse:
    from app.core.errors import error_response
    return error_response(
        status_code=429,
        code="RATE_LIMIT_EXCEEDED",
        message="Too many requests. Please slow down.",
        details={"limit": str(exc.limit.limit)}
    )
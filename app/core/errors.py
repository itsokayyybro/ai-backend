from fastapi import Request, HTTPException
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError


def error_response(
    status_code: int,
    code: str,
    message: str,
    details=None
) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={
            "error": True,
            "code": code,
            "message": message,
            "details": details,
        }
    )


async def http_exception_handler(
    request: Request,
    exc: HTTPException
) -> JSONResponse:
    codes = {
        400: "BAD_REQUEST",
        401: "UNAUTHORIZED",
        403: "FORBIDDEN",
        404: "NOT_FOUND",
        409: "CONFLICT",
        429: "RATE_LIMIT_EXCEEDED",
        500: "INTERNAL_SERVER_ERROR",
        504: "GATEWAY_TIMEOUT",
    }

    code = codes.get(exc.status_code, "ERROR")

    return error_response(
        status_code=exc.status_code,
        code=code,
        message=exc.detail,
    )


async def validation_exception_handler(
    request: Request,
    exc: RequestValidationError
) -> JSONResponse:
    return error_response(
        status_code=422,
        code="VALIDATION_ERROR",
        message="Request validation failed",
        details=[
            {
                "field": ".".join(str(x) for x in err["loc"]),
                "message": err["msg"],
            }
            for err in exc.errors()
        ]
    )
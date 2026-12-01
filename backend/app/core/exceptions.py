import logging
from typing import Any, Optional
from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger(__name__)


class AppException(Exception):
    """Base application exception producing consistent JSON error envelopes."""

    def __init__(
        self,
        message: str,
        status_code: int = status.HTTP_400_BAD_REQUEST,
        data: Optional[Any] = None,
    ) -> None:
        self.message = message
        self.status_code = status_code
        self.data = data
        super().__init__(message)


class BadRequestException(AppException):
    def __init__(self, message: str = "Bad request", data: Optional[Any] = None) -> None:
        super().__init__(message=message, status_code=status.HTTP_400_BAD_REQUEST, data=data)


class UnauthorizedException(AppException):
    def __init__(self, message: str = "Authentication required", data: Optional[Any] = None) -> None:
        super().__init__(message=message, status_code=status.HTTP_401_UNAUTHORIZED, data=data)


class ForbiddenException(AppException):
    def __init__(self, message: str = "Access denied", data: Optional[Any] = None) -> None:
        super().__init__(message=message, status_code=status.HTTP_403_FORBIDDEN, data=data)


class NotFoundException(AppException):
    def __init__(self, message: str = "Resource not found", data: Optional[Any] = None) -> None:
        super().__init__(message=message, status_code=status.HTTP_404_NOT_FOUND, data=data)


class ConflictException(AppException):
    def __init__(self, message: str = "Resource conflict", data: Optional[Any] = None) -> None:
        super().__init__(message=message, status_code=status.HTTP_409_CONFLICT, data=data)


class ValidationException(AppException):
    def __init__(self, message: str = "Validation failed", data: Optional[Any] = None) -> None:
        super().__init__(
            message=message,
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            data=data,
        )


def error_response(
    status_code: int,
    message: str,
    data: Optional[Any] = None,
    headers: Optional[dict] = None,
) -> JSONResponse:
    """Build standardized error JSONResponse."""
    return JSONResponse(
        status_code=status_code,
        content={"success": False, "message": message, "data": data},
        headers=headers,
    )


def register_exception_handlers(app: FastAPI) -> None:
    """Register global exception handlers on the FastAPI application."""

    @app.exception_handler(AppException)
    async def handle_app_exception(request: Request, exc: AppException) -> JSONResponse:
        headers = (
            {"WWW-Authenticate": "Bearer"}
            if exc.status_code == status.HTTP_401_UNAUTHORIZED
            else None
        )
        return error_response(
            status_code=exc.status_code,
            message=exc.message,
            data=exc.data,
            headers=headers,
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_exception(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        errors = []
        for err in exc.errors():
            loc = ".".join(str(part) for part in err.get("loc", []) if part != "body")
            msg = err.get("msg", "Invalid value")
            errors.append({"field": loc, "message": msg})
        first_msg = errors[0]["message"] if errors else "Request validation error"
        return error_response(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            message=first_msg,
            data={"errors": errors},
        )

    @app.exception_handler(StarletteHTTPException)
    async def handle_http_exception(
        request: Request, exc: StarletteHTTPException
    ) -> JSONResponse:
        return error_response(
            status_code=exc.status_code,
            message=str(exc.detail),
            data=None,
        )

    @app.exception_handler(Exception)
    async def handle_unexpected_exception(request: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled exception on %s %s", request.method, request.url.path)
        return error_response(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            message="An unexpected internal error occurred",
            data=None,
        )

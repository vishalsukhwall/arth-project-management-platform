from typing import Any, Optional
from app.core.exceptions import ForbiddenException, ValidationException


class AuthorizationError(ForbiddenException):
    """Raised when a centralized PBAC policy denies access (HTTP 403)."""

    def __init__(self, message: str = "You do not have permission to perform this action", data: Optional[Any] = None) -> None:
        super().__init__(message=message, data=data)


class PolicyValidationError(ValidationException):
    """Raised when a state-transition policy validation condition fails (HTTP 422)."""

    def __init__(self, message: str = "Policy validation failed", data: Optional[Any] = None) -> None:
        super().__init__(message=message, data=data)

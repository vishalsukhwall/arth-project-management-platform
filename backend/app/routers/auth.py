from fastapi import APIRouter, Depends, status
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from app.core.security import bearer_scheme, get_current_user
from app.database.connection import get_db
from app.models.user import User
from app.schemas import APIResponse
from app.schemas.user import (
    AuthTokenResponse,
    UserLoginRequest,
    UserRegisterRequest,
    UserResponse,
)
from app.services import auth_service

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=APIResponse[UserResponse],
    status_code=status.HTTP_201_CREATED,
)
def register(
    payload: UserRegisterRequest,
    db: Session = Depends(get_db),
) -> APIResponse[UserResponse]:
    """Register a new user account."""
    user = auth_service.register_user(db, payload)
    return APIResponse(
        success=True,
        message="User registered successfully",
        data=UserResponse.model_validate(user),
    )


@router.post(
    "/login",
    response_model=APIResponse[AuthTokenResponse],
    status_code=status.HTTP_200_OK,
)
def login(
    payload: UserLoginRequest,
    db: Session = Depends(get_db),
) -> APIResponse[AuthTokenResponse]:
    """Authenticate user credentials and return a JWT access token."""
    auth_data = auth_service.authenticate_user(db, payload)
    return APIResponse(
        success=True,
        message="Login successful",
        data=auth_data,
    )


@router.post(
    "/logout",
    response_model=APIResponse[None],
    status_code=status.HTTP_200_OK,
)
def logout(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    current_user: User = Depends(get_current_user),
) -> APIResponse[None]:
    """Invalidate the current bearer token and log the user out."""
    if credentials is not None:
        auth_service.logout_user(credentials.credentials)
    return APIResponse(
        success=True,
        message="Logged out successfully",
        data=None,
    )


@router.get(
    "/me",
    response_model=APIResponse[UserResponse],
    status_code=status.HTTP_200_OK,
)
def get_me(
    current_user: User = Depends(get_current_user),
) -> APIResponse[UserResponse]:
    """Return the authenticated user's profile."""
    return APIResponse(
        success=True,
        message="Authenticated user retrieved",
        data=UserResponse.model_validate(current_user),
    )

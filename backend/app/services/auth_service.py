import logging
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictException, UnauthorizedException
from app.core.security import (
    create_access_token,
    hash_password,
    revoke_token,
    verify_password,
)
from app.models.user import User
from app.schemas.user import AuthTokenResponse, UserLoginRequest, UserRegisterRequest, UserResponse

logger = logging.getLogger(__name__)


def register_user(db: Session, payload: UserRegisterRequest) -> User:
    """Create a new registered user with a unique email and bcrypt-hashed password."""
    existing = db.query(User).filter(User.email == payload.email).first()
    if existing is not None:
        raise ConflictException("An account with this email already exists")

    user = User(
        name=payload.name,
        email=payload.email,
        password_hash=hash_password(payload.password),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    logger.info("Registered new user id=%s email=%s", user.id, user.email)
    return user


def authenticate_user(db: Session, payload: UserLoginRequest) -> AuthTokenResponse:
    """Verify credentials and issue a signed JWT access token."""
    user = db.query(User).filter(User.email == payload.email).first()
    if user is None or not verify_password(payload.password, user.password_hash):
        raise UnauthorizedException("Invalid email or password")

    access_token = create_access_token(subject=user.id)
    logger.info("User logged in id=%s", user.id)
    return AuthTokenResponse(
        access_token=access_token,
        token_type="bearer",
        user=UserResponse.model_validate(user),
    )


def logout_user(token: str) -> None:
    """Revoke the active JWT token so it cannot be reused."""
    revoke_token(token)
    logger.info("User token revoked via logout")

from datetime import datetime, timedelta, timezone
from threading import Lock
from typing import Any, Dict, Optional
import uuid

import bcrypt
import jwt
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import UnauthorizedException
from app.database.connection import get_db
from app.models.user import User

bearer_scheme = HTTPBearer(auto_error=False)

# Thread-safe in-memory store for revoked JWT IDs (jti -> exp timestamp)
_revoked_tokens: Dict[str, float] = {}
_revoked_lock = Lock()


def hash_password(password: str) -> str:
    """Hash a plaintext password using bcrypt."""
    password_bytes = password.encode("utf-8")
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(password_bytes, salt).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plaintext password against a stored bcrypt hash."""
    try:
        return bcrypt.checkpw(
            plain_password.encode("utf-8"),
            hashed_password.encode("utf-8"),
        )
    except ValueError:
        return False


def create_access_token(
    subject: Any,
    expires_delta: Optional[timedelta] = None,
) -> str:
    """Generate a signed JWT access token with sub, iat, exp, and jti claims."""
    now = datetime.now(timezone.utc)
    expire = now + (
        expires_delta
        if expires_delta is not None
        else timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    payload = {
        "sub": str(subject),
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp()),
        "jti": uuid.uuid4().hex,
    }
    return jwt.encode(
        payload,
        settings.JWT_SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM,
    )


def revoke_token(token: str) -> None:
    """Add a token's jti to the revocation list until its expiration."""
    try:
        payload = jwt.decode(
            token,
            settings.JWT_SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM],
        )
    except jwt.PyJWTError:
        return

    jti = payload.get("jti")
    exp = float(payload.get("exp", 0))
    if not jti:
        return

    now_ts = datetime.now(timezone.utc).timestamp()
    with _revoked_lock:
        expired_keys = [k for k, v in _revoked_tokens.items() if v <= now_ts]
        for k in expired_keys:
            _revoked_tokens.pop(k, None)
        _revoked_tokens[jti] = exp


def is_token_revoked(jti: Optional[str]) -> bool:
    """Check whether a token ID has been revoked."""
    if not jti:
        return False
    now_ts = datetime.now(timezone.utc).timestamp()
    with _revoked_lock:
        exp = _revoked_tokens.get(jti)
        if exp is None:
            return False
        if exp <= now_ts:
            _revoked_tokens.pop(jti, None)
            return False
        return True


def decode_access_token(token: str) -> Dict[str, Any]:
    """Decode and validate a JWT access token."""
    try:
        payload = jwt.decode(
            token,
            settings.JWT_SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM],
            options={"require": ["sub", "exp", "iat"]},
        )
    except jwt.ExpiredSignatureError as exc:
        raise UnauthorizedException("Access token has expired") from exc
    except jwt.PyJWTError as exc:
        raise UnauthorizedException("Invalid authentication token") from exc

    if is_token_revoked(payload.get("jti")):
        raise UnauthorizedException("Token has been logged out")

    return payload


def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    """FastAPI dependency returning the currently authenticated User."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise UnauthorizedException("Missing or invalid authorization header")

    payload = decode_access_token(credentials.credentials)
    subject = payload.get("sub")
    if subject is None:
        raise UnauthorizedException("Invalid token subject")

    try:
        user_id = int(subject)
    except (TypeError, ValueError) as exc:
        raise UnauthorizedException("Invalid token subject") from exc

    user = db.query(User).filter(User.id == user_id).first()
    if user is None:
        raise UnauthorizedException("Authenticated user no longer exists")

    return user

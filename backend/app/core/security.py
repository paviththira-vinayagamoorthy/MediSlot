from datetime import datetime, timedelta, timezone
from functools import lru_cache
import secrets

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from fastapi import HTTPException, status
from jwt.exceptions import InvalidTokenError

from app.core.config import get_settings

JWT_ALGORITHM = "HS256"
JWT_ISSUER = "medislot-api"
password_hasher = PasswordHasher()


def _jwt_secret() -> str:
    secret = get_settings().jwt_secret.get_secret_value()
    if len(secret.encode("utf-8")) < 32:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authentication is not configured.",
        )
    return secret


def hash_password(password: str) -> str:
    return password_hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return password_hasher.verify(password_hash, password)
    except VerificationError:
        return False


@lru_cache(maxsize=1)
def dummy_password_hash() -> str:
    return hash_password(secrets.token_urlsafe(32))


def create_access_token(
    subject: int,
    expires_delta: timedelta | None = None,
) -> str:
    settings = get_settings()
    now = datetime.now(timezone.utc)
    lifetime = expires_delta or timedelta(minutes=settings.jwt_access_token_minutes)
    claims = {
        "sub": str(subject),
        "iat": now,
        "exp": now + lifetime,
        "iss": JWT_ISSUER,
    }
    return jwt.encode(claims, _jwt_secret(), algorithm=JWT_ALGORITHM)


def decode_access_token(token: str) -> int:
    claims = jwt.decode(
        token,
        _jwt_secret(),
        algorithms=[JWT_ALGORITHM],
        issuer=JWT_ISSUER,
        options={"require": ["exp", "iat", "iss", "sub"]},
    )
    subject = claims.get("sub")
    try:
        user_id = int(subject)
    except (TypeError, ValueError) as exc:
        raise InvalidTokenError("Invalid token subject.") from exc
    if user_id <= 0:
        raise InvalidTokenError("Invalid token subject.")
    return user_id

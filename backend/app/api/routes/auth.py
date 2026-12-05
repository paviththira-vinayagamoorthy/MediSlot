from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.core.config import get_settings
from app.core.security import (
    create_access_token,
    dummy_password_hash,
    hash_password,
    verify_password,
)
from app.database import get_db_session
from app.models.enums import UserRole
from app.models.user import User
from app.schemas.auth import AuthTokenResponse, LoginRequest, RegisterRequest, UserRead

router = APIRouter(prefix="/api/auth", tags=["authentication"])
DatabaseSession = Annotated[Session, Depends(get_db_session)]


def _auth_response(user: User) -> AuthTokenResponse:
    settings = get_settings()
    return AuthTokenResponse(
        access_token=create_access_token(user.id),
        expires_in=settings.jwt_access_token_minutes * 60,
        user=UserRead.model_validate(user),
    )


@router.post(
    "/register",
    response_model=AuthTokenResponse,
    status_code=status.HTTP_201_CREATED,
)
def register_patient(payload: RegisterRequest, session: DatabaseSession) -> AuthTokenResponse:
    email = str(payload.email).casefold()
    existing = session.scalar(select(User.id).where(User.email == email))
    if existing is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="An account with this email already exists.")

    user = User(
        full_name=payload.full_name,
        email=email,
        phone=payload.phone,
        password_hash=hash_password(payload.password.get_secret_value()),
        role=UserRole.PATIENT,
        is_active=True,
    )
    session.add(user)
    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        ) from exc
    session.refresh(user)
    return _auth_response(user)


@router.post("/login", response_model=AuthTokenResponse)
def login(payload: LoginRequest, session: DatabaseSession) -> AuthTokenResponse:
    email = str(payload.email).casefold()
    user = session.scalar(select(User).where(User.email == email))
    stored_hash = user.password_hash if user is not None and user.password_hash else dummy_password_hash()
    password_valid = verify_password(payload.password.get_secret_value(), stored_hash)
    if user is None or not user.is_active or not password_valid:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return _auth_response(user)


@router.get("/me", response_model=UserRead)
def read_current_user(
    current_user: Annotated[User, Depends(get_current_user)],
) -> User:
    return current_user

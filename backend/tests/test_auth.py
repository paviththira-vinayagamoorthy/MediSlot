from collections.abc import Generator

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.dependencies import get_current_user, require_roles
from app.database import get_db_session
from app.main import app
from app.models import Base, User
from app.models.enums import UserRole


@pytest.fixture
def client() -> Generator[TestClient, None, None]:
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    test_session = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    def override_session() -> Generator[Session, None, None]:
        with test_session() as session:
            yield session

    app.dependency_overrides[get_db_session] = override_session
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()
        Base.metadata.drop_all(engine)
        engine.dispose()


def _registration_payload(**overrides: str) -> dict[str, str]:
    return {
        "full_name": "Avery Patient",
        "email": "avery@example.com",
        "password": "a-strong-demo-password",
        **overrides,
    }


def test_registration_creates_patient_and_never_returns_password(client: TestClient) -> None:
    password = "a-strong-demo-password"
    response = client.post("/api/auth/register", json=_registration_payload(password=password))

    assert response.status_code == 201
    body = response.json()
    assert body["user"]["role"] == "patient"
    assert body["token_type"] == "bearer"
    assert "password" not in body
    assert "password_hash" not in body
    assert password not in response.text


def test_registration_rejects_role_escalation_and_short_password(client: TestClient) -> None:
    escalation = client.post("/api/auth/register", json=_registration_payload(role="admin"))
    password_sentinel = "tiny-pass"
    short_password = client.post(
        "/api/auth/register",
        json=_registration_payload(password=password_sentinel),
    )

    assert escalation.status_code == 422
    assert short_password.status_code == 422
    assert password_sentinel not in short_password.text


def test_duplicate_registration_returns_conflict(client: TestClient) -> None:
    assert client.post("/api/auth/register", json=_registration_payload()).status_code == 201
    response = client.post("/api/auth/register", json=_registration_payload())

    assert response.status_code == 409


def test_login_and_me_require_valid_credentials(client: TestClient) -> None:
    client.post("/api/auth/register", json=_registration_payload())
    invalid = client.post(
        "/api/auth/login",
        json={"email": "avery@example.com", "password": "incorrect-password"},
    )
    valid = client.post(
        "/api/auth/login",
        json={"email": "avery@example.com", "password": "a-strong-demo-password"},
    )
    unauthorized = client.get("/api/auth/me")
    current_user = client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {valid.json()['access_token']}"},
    )

    assert invalid.status_code == 401
    assert invalid.json()["detail"] == "Invalid email or password."
    assert unauthorized.status_code == 401
    assert current_user.status_code == 200
    assert current_user.json()["email"] == "avery@example.com"
    assert "password_hash" not in current_user.json()


def test_role_guard_allows_only_configured_roles() -> None:
    admin_guard = require_roles(UserRole.ADMIN)
    patient = User(full_name="Patient", email="p@example.test", role=UserRole.PATIENT)
    admin = User(full_name="Admin", email="a@example.test", role=UserRole.ADMIN)

    with pytest.raises(HTTPException) as denied:
        admin_guard(patient)

    assert denied.value.status_code == 403
    assert admin_guard(admin) is admin


def test_expired_token_is_rejected(client: TestClient) -> None:
    from datetime import timedelta

    from app.core.security import create_access_token

    token = create_access_token(subject=1, expires_delta=timedelta(seconds=-1))
    response = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 401

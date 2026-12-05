from collections.abc import Generator
from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.security import create_access_token
from app.database import get_db_session
from app.main import app
from app.models import Base, Doctor, DoctorAvailability, Specialty, User
from app.models.enums import UserRole


@pytest.fixture
def clinic_client() -> Generator[tuple[TestClient, dict[str, object]], None, None]:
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
    with test_session() as session:
        specialty = Specialty(name="Family Medicine", slug="family-medicine", is_active=True)
        patient = User(full_name="Pat One", email="pat@example.test", role=UserRole.PATIENT, is_active=True)
        other_patient = User(
            full_name="Pat Two",
            email="other@example.test",
            role=UserRole.PATIENT,
            is_active=True,
        )
        doctor_user = User(full_name="Dr One", email="doctor@example.test", role=UserRole.DOCTOR, is_active=True)
        other_doctor_user = User(
            full_name="Dr Two",
            email="other-doctor@example.test",
            role=UserRole.DOCTOR,
            is_active=True,
        )
        admin = User(full_name="Admin", email="admin@example.test", role=UserRole.ADMIN, is_active=True)
        doctor = Doctor(
            user=doctor_user,
            specialty=specialty,
            license_number="LIC-ONE",
            qualifications="MD",
            consultation_fee=Decimal("75.00"),
            is_active=True,
        )
        other_doctor = Doctor(
            user=other_doctor_user,
            specialty=specialty,
            license_number="LIC-TWO",
            qualifications="MD",
            consultation_fee=Decimal("90.00"),
            is_active=True,
        )
        session.add_all([patient, other_patient, admin, doctor, other_doctor])
        session.flush()

        booking_date = date.today() + timedelta(days=(7 - date.today().weekday()))
        session.add(
            DoctorAvailability(
                doctor_id=doctor.id,
                day_of_week=booking_date.weekday(),
                start_time=time(12, 0),
                end_time=time(13, 0),
                slot_duration_minutes=30,
                is_available=True,
            )
        )
        session.commit()
        context: dict[str, object] = {
            "patient_id": patient.id,
            "other_patient_id": other_patient.id,
            "doctor_id": doctor.id,
            "other_doctor_id": other_doctor_user.id,
            "admin_id": admin.id,
            "booking_date": booking_date,
            "starts_at": datetime.combine(booking_date, time(12, 0), tzinfo=timezone.utc),
        }

    def token_for(user_id: int) -> str:
        return create_access_token(user_id)

    context["token_for"] = token_for
    try:
        with TestClient(app) as test_client:
            yield test_client, context
    finally:
        app.dependency_overrides.clear()
        Base.metadata.drop_all(engine)
        engine.dispose()


def _headers(context: dict[str, object], key: str = "patient_id") -> dict[str, str]:
    token_for = context["token_for"]
    user_id = context[key]
    return {"Authorization": f"Bearer {token_for(user_id)}"}  # type: ignore[operator]


def _book(client: TestClient, context: dict[str, object]) -> object:
    starts_at = context["starts_at"]
    return client.post(
        "/api/appointments",
        headers=_headers(context),
        json={
            "doctor_id": context["doctor_id"],
            "starts_at": starts_at.isoformat(),  # type: ignore[union-attr]
            "reason": "Annual checkup",
        },
    )


def test_booking_uses_backend_fee_and_public_catalog_is_registered(
    clinic_client: tuple[TestClient, dict[str, object]],
) -> None:
    client, context = clinic_client

    doctors = client.get("/api/doctors?specialty=FAMILY-MEDICINE")
    booked = _book(client, context)

    assert doctors.status_code == 200
    assert len(doctors.json()) == 2
    assert "password_hash" not in doctors.text
    assert booked.status_code == 201
    assert booked.json()["consultation_fee"] == "75.00"
    assert booked.json()["status"] == "pending"
    assert booked.json()["patient_id"] == context["patient_id"]


def test_duplicate_slot_conflicts_then_cancellation_releases_slot(
    clinic_client: tuple[TestClient, dict[str, object]],
) -> None:
    client, context = clinic_client

    first = _book(client, context)
    duplicate = _book(client, context)
    cancelled = client.post(
        f"/api/patient/appointments/{first.json()['id']}/cancel",
        headers=_headers(context),
    )
    after_cancel = _book(client, context)

    assert first.status_code == 201
    assert duplicate.status_code == 409
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "cancelled"
    assert after_cancel.status_code == 201


def test_booking_rejects_unavailable_and_past_slots(
    clinic_client: tuple[TestClient, dict[str, object]],
) -> None:
    client, context = clinic_client
    base = context["starts_at"]
    unavailable = client.post(
        "/api/appointments",
        headers=_headers(context),
        json={
            "doctor_id": context["doctor_id"],
            "starts_at": (base + timedelta(hours=2)).isoformat(),  # type: ignore[operator,union-attr]
        },
    )
    past = client.post(
        "/api/appointments",
        headers=_headers(context),
        json={
            "doctor_id": context["doctor_id"],
            "starts_at": (datetime.now(timezone.utc) - timedelta(days=1)).isoformat(),
        },
    )

    assert unavailable.status_code == 409
    assert past.status_code == 422


def test_role_and_appointment_ownership_are_enforced(
    clinic_client: tuple[TestClient, dict[str, object]],
) -> None:
    client, context = clinic_client
    booked = _book(client, context)
    appointment_id = booked.json()["id"]

    patient_admin_list = client.get(
        "/api/admin/appointments",
        headers=_headers(context),
    )
    doctor_admin_list = client.get(
        "/api/admin/appointments",
        headers=_headers(context, "other_doctor_id"),
    )
    other_patient_cancel = client.post(
        f"/api/patient/appointments/{appointment_id}/cancel",
        headers=_headers(context, "other_patient_id"),
    )
    other_doctor_update = client.patch(
        f"/api/doctor/appointments/{appointment_id}/status",
        headers=_headers(context, "other_doctor_id"),
        json={"status": "confirmed"},
    )

    assert patient_admin_list.status_code == 403
    assert doctor_admin_list.status_code == 403
    assert other_patient_cancel.status_code == 404
    assert other_doctor_update.status_code == 404

from datetime import date, datetime, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.database import get_db_session
from app.models.doctor import Doctor
from app.models.specialty import Specialty
from app.schemas.clinic import AvailableSlotRead, DoctorPublicRead, SpecialtyRead
from app.services.clinic import active_doctor_statement, available_slot_starts, doctor_public_read

router = APIRouter(tags=["catalog"])
DatabaseSession = Annotated[Session, Depends(get_db_session)]


@router.get("/api/specialties", response_model=list[SpecialtyRead])
def list_specialties(session: DatabaseSession) -> list[Specialty]:
    return list(
        session.scalars(
            select(Specialty)
            .where(Specialty.is_active.is_(True))
            .order_by(Specialty.name)
        ).all()
    )


@router.get("/api/doctors", response_model=list[DoctorPublicRead])
def list_doctors(
    session: DatabaseSession,
    specialty_id: int | None = Query(default=None, gt=0),
    specialty: str | None = Query(default=None, min_length=1, max_length=120),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
) -> list[DoctorPublicRead]:
    if specialty_id is not None and specialty is not None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Use either specialty_id or specialty, not both.",
        )
    statement = active_doctor_statement()
    if specialty_id is not None:
        statement = statement.where(Doctor.specialty_id == specialty_id)
    if specialty is not None:
        normalized = specialty.strip().casefold()
        statement = statement.where(
            or_(
                func.lower(Specialty.slug) == normalized,
                func.lower(Specialty.name) == normalized,
            )
        )
    doctors = session.scalars(
        statement.order_by(Doctor.id).offset(offset).limit(limit)
    ).all()
    return [doctor_public_read(doctor) for doctor in doctors]


@router.get("/api/doctors/{doctor_id}", response_model=DoctorPublicRead)
def get_doctor(doctor_id: int, session: DatabaseSession) -> DoctorPublicRead:
    doctor = session.scalar(active_doctor_statement().where(Doctor.id == doctor_id))
    if doctor is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Doctor not found.")
    return doctor_public_read(doctor)


@router.get(
    "/api/doctors/{doctor_id}/availability",
    response_model=list[AvailableSlotRead],
)
def list_doctor_slots(
    doctor_id: int,
    requested_date: Annotated[date, Query(alias="date")],
    session: DatabaseSession,
) -> list[AvailableSlotRead]:
    today = datetime.now(timezone.utc).date()
    if requested_date < today:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Availability cannot be requested for a past date.",
        )
    doctor = session.scalar(active_doctor_statement().where(Doctor.id == doctor_id))
    if doctor is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Doctor not found.")
    return [
        AvailableSlotRead(starts_at=slot.replace(tzinfo=timezone.utc))
        for slot in available_slot_starts(session, doctor_id, requested_date)
    ]

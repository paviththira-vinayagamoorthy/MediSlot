from datetime import datetime, timedelta, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.dependencies import PatientUser
from app.database import get_db_session
from app.models.appointment import Appointment
from app.models.doctor import Doctor
from app.models.doctor_availability import DoctorAvailability
from app.models.enums import AppointmentStatus
from app.models.user import User
from app.schemas.clinic import AppointmentCreate, AppointmentRead
from app.services.clinic import (
    active_doctor_statement,
    appointment_load_options,
    appointment_read,
    validate_status_transition,
)

router = APIRouter(prefix="/api", tags=["appointments"])
DatabaseSession = Annotated[Session, Depends(get_db_session)]


def _has_matching_availability(
    windows: list[DoctorAvailability],
    starts_at: datetime,
) -> bool:
    if starts_at.second or starts_at.microsecond:
        return False
    for window in windows:
        window_start = datetime.combine(starts_at.date(), window.start_time)
        window_end = datetime.combine(starts_at.date(), window.end_time)
        slot_duration = timedelta(minutes=window.slot_duration_minutes)
        if window_start <= starts_at and starts_at + slot_duration <= window_end:
            offset_seconds = (starts_at - window_start).total_seconds()
            if offset_seconds % slot_duration.total_seconds() == 0:
                return True
    return False


@router.post(
    "/appointments",
    response_model=AppointmentRead,
    status_code=status.HTTP_201_CREATED,
)
def book_appointment(
    payload: AppointmentCreate,
    current_user: PatientUser,
    session: DatabaseSession,
) -> AppointmentRead:
    starts_at = payload.starts_at
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    if starts_at <= now:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Appointments must be booked for a future time.",
        )

    doctor = session.scalar(
        active_doctor_statement()
        .where(Doctor.id == payload.doctor_id)
        .with_for_update()
    )
    if doctor is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Doctor not found.")

    windows = list(
        session.scalars(
            select(DoctorAvailability)
            .where(
                DoctorAvailability.doctor_id == doctor.id,
                DoctorAvailability.day_of_week == starts_at.weekday(),
                DoctorAvailability.is_available.is_(True),
            )
            .with_for_update()
        ).all()
    )
    if not _has_matching_availability(windows, starts_at):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="The requested time is not in the doctor's available schedule.",
        )

    already_booked = session.scalar(
        select(Appointment.id)
        .where(
            Appointment.doctor_id == doctor.id,
            Appointment.starts_at == starts_at,
            Appointment.status != AppointmentStatus.CANCELLED,
        )
        .with_for_update()
    )
    if already_booked is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="That appointment slot is already booked.")

    appointment = Appointment(
        patient_id=current_user.id,
        doctor_id=doctor.id,
        starts_at=starts_at,
        status=AppointmentStatus.PENDING,
        consultation_fee=doctor.consultation_fee,
        reason=payload.reason,
    )
    session.add(appointment)
    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="That appointment slot is no longer available.",
        ) from exc
    session.refresh(appointment)
    return appointment_read(appointment)


@router.get("/patient/appointments", response_model=list[AppointmentRead])
def list_patient_appointments(
    current_user: PatientUser,
    session: DatabaseSession,
) -> list[AppointmentRead]:
    appointments = session.scalars(
        select(Appointment)
        .where(Appointment.patient_id == current_user.id)
        .options(*appointment_load_options())
        .order_by(Appointment.starts_at.desc())
    ).all()
    return [appointment_read(appointment) for appointment in appointments]


@router.post(
    "/patient/appointments/{appointment_id}/cancel",
    response_model=AppointmentRead,
)
def cancel_patient_appointment(
    appointment_id: int,
    current_user: PatientUser,
    session: DatabaseSession,
) -> AppointmentRead:
    appointment = session.scalar(
        select(Appointment)
        .where(
            Appointment.id == appointment_id,
            Appointment.patient_id == current_user.id,
        )
        .options(*appointment_load_options())
        .with_for_update()
    )
    if appointment is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Appointment not found.")
    if appointment.starts_at <= datetime.now(timezone.utc).replace(tzinfo=None):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Past appointments cannot be cancelled.",
        )
    validate_status_transition(appointment.status, AppointmentStatus.CANCELLED)
    appointment.status = AppointmentStatus.CANCELLED
    session.commit()
    session.refresh(appointment)
    return appointment_read(appointment)

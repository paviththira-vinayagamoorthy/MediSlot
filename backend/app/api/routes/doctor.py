from datetime import time
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.dependencies import DoctorUser
from app.database import get_db_session
from app.models.appointment import Appointment
from app.models.doctor import Doctor
from app.models.doctor_availability import DoctorAvailability
from app.schemas.clinic import (
    AppointmentRead,
    AppointmentStatusUpdate,
    AvailabilityCreate,
    AvailabilityRead,
    AvailabilityUpdate,
)
from app.services.clinic import (
    appointment_load_options,
    appointment_read,
    doctor_profile,
    validate_status_transition,
)

router = APIRouter(prefix="/api/doctor", tags=["doctor"])
DatabaseSession = Annotated[Session, Depends(get_db_session)]


def _validate_window(
    session: Session,
    doctor_id: int,
    day_of_week: int,
    start_time: time,
    end_time: time,
    *,
    exclude_id: int | None = None,
) -> None:
    if start_time >= end_time:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="start_time must be earlier than end_time.",
        )
    statement = select(DoctorAvailability).where(
        DoctorAvailability.doctor_id == doctor_id,
        DoctorAvailability.day_of_week == day_of_week,
    )
    if exclude_id is not None:
        statement = statement.where(DoctorAvailability.id != exclude_id)
    for existing in session.scalars(statement).all():
        if start_time < existing.end_time and end_time > existing.start_time:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Availability windows cannot overlap.",
            )


def _active_doctor(session: Session, user_id: int, *, lock: bool = False) -> Doctor:
    doctor = doctor_profile(session, user_id, lock=lock)
    if not doctor.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Doctor profile is inactive.")
    return doctor


@router.get("/availability", response_model=list[AvailabilityRead])
def list_own_availability(
    current_user: DoctorUser,
    session: DatabaseSession,
) -> list[DoctorAvailability]:
    doctor = doctor_profile(session, current_user.id)
    return list(
        session.scalars(
            select(DoctorAvailability)
            .where(DoctorAvailability.doctor_id == doctor.id)
            .order_by(DoctorAvailability.day_of_week, DoctorAvailability.start_time)
        ).all()
    )


@router.post(
    "/availability",
    response_model=AvailabilityRead,
    status_code=status.HTTP_201_CREATED,
)
def create_availability(
    payload: AvailabilityCreate,
    current_user: DoctorUser,
    session: DatabaseSession,
) -> DoctorAvailability:
    doctor = _active_doctor(session, current_user.id, lock=True)
    _validate_window(
        session,
        doctor.id,
        payload.day_of_week,
        payload.start_time,
        payload.end_time,
    )
    availability = DoctorAvailability(doctor_id=doctor.id, **payload.model_dump())
    session.add(availability)
    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Availability conflicts with an existing schedule.",
        ) from exc
    session.refresh(availability)
    return availability


@router.put("/availability/{availability_id}", response_model=AvailabilityRead)
def update_availability(
    availability_id: int,
    payload: AvailabilityUpdate,
    current_user: DoctorUser,
    session: DatabaseSession,
) -> DoctorAvailability:
    doctor = _active_doctor(session, current_user.id, lock=True)
    availability = session.scalar(
        select(DoctorAvailability)
        .where(
            DoctorAvailability.id == availability_id,
            DoctorAvailability.doctor_id == doctor.id,
        )
        .with_for_update()
    )
    if availability is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Availability not found.")
    updates = payload.model_dump(exclude_unset=True)
    for key in ("day_of_week", "start_time", "end_time", "slot_duration_minutes"):
        if key in updates and updates[key] is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"{key} cannot be null.",
            )
    values = {
        "day_of_week": updates.get("day_of_week", availability.day_of_week),
        "start_time": updates.get("start_time", availability.start_time),
        "end_time": updates.get("end_time", availability.end_time),
    }
    _validate_window(
        session,
        doctor.id,
        values["day_of_week"],
        values["start_time"],
        values["end_time"],
        exclude_id=availability.id,
    )
    for key, value in updates.items():
        setattr(availability, key, value)
    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Availability conflicts with an existing schedule.",
        ) from exc
    session.refresh(availability)
    return availability


@router.delete("/availability/{availability_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_availability(
    availability_id: int,
    current_user: DoctorUser,
    session: DatabaseSession,
) -> Response:
    doctor = _active_doctor(session, current_user.id, lock=True)
    availability = session.scalar(
        select(DoctorAvailability).where(
            DoctorAvailability.id == availability_id,
            DoctorAvailability.doctor_id == doctor.id,
        )
    )
    if availability is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Availability not found.")
    session.delete(availability)
    session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/appointments", response_model=list[AppointmentRead])
def list_own_appointments(
    current_user: DoctorUser,
    session: DatabaseSession,
) -> list[AppointmentRead]:
    doctor = doctor_profile(session, current_user.id)
    appointments = session.scalars(
        select(Appointment)
        .where(Appointment.doctor_id == doctor.id)
        .options(*appointment_load_options())
        .order_by(Appointment.starts_at.desc())
    ).all()
    return [appointment_read(appointment) for appointment in appointments]


@router.patch(
    "/appointments/{appointment_id}/status",
    response_model=AppointmentRead,
)
def update_own_appointment_status(
    appointment_id: int,
    payload: AppointmentStatusUpdate,
    current_user: DoctorUser,
    session: DatabaseSession,
) -> AppointmentRead:
    doctor = doctor_profile(session, current_user.id)
    appointment = session.scalar(
        select(Appointment)
        .where(
            Appointment.id == appointment_id,
            Appointment.doctor_id == doctor.id,
        )
        .options(*appointment_load_options())
        .with_for_update()
    )
    if appointment is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Appointment not found.")
    validate_status_transition(appointment.status, payload.status)
    appointment.status = payload.status
    session.commit()
    session.refresh(appointment)
    return appointment_read(appointment)

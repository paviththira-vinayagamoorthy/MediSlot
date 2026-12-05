from datetime import date, datetime, time, timedelta, timezone

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload, selectinload

from app.models.appointment import Appointment
from app.models.doctor import Doctor
from app.models.doctor_availability import DoctorAvailability
from app.models.enums import AppointmentStatus
from app.models.specialty import Specialty
from app.models.user import User
from app.schemas.clinic import AppointmentRead, DoctorAdminRead, DoctorPublicRead


def doctor_profile(
    session: Session,
    user_id: int,
    *,
    lock: bool = False,
) -> Doctor:
    statement = select(Doctor).where(Doctor.user_id == user_id)
    if lock:
        statement = statement.with_for_update()
    doctor = session.scalar(statement)
    if doctor is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Doctor profile is not configured.",
        )
    return doctor


def active_doctor_statement():
    return (
        select(Doctor)
        .join(Doctor.user)
        .join(Doctor.specialty)
        .where(
            Doctor.is_active.is_(True),
            User.is_active.is_(True),
            Specialty.is_active.is_(True),
        )
        .options(joinedload(Doctor.user), joinedload(Doctor.specialty))
    )


def doctor_public_read(doctor: Doctor) -> DoctorPublicRead:
    return DoctorPublicRead(
        id=doctor.id,
        full_name=doctor.user.full_name,
        specialty_id=doctor.specialty_id,
        specialty_name=doctor.specialty.name,
        specialty_slug=doctor.specialty.slug,
        license_number=doctor.license_number,
        qualifications=doctor.qualifications,
        consultation_fee=doctor.consultation_fee,
        bio=doctor.bio,
    )


def doctor_admin_read(doctor: Doctor) -> DoctorAdminRead:
    return DoctorAdminRead(
        **doctor_public_read(doctor).model_dump(),
        email=doctor.user.email,
        phone=doctor.user.phone,
        is_active=doctor.is_active,
        user_is_active=doctor.user.is_active,
    )


def appointment_read(appointment: Appointment) -> AppointmentRead:
    return AppointmentRead(
        id=appointment.id,
        patient_id=appointment.patient_id,
        patient_name=appointment.patient.full_name,
        doctor_id=appointment.doctor_id,
        doctor_name=appointment.doctor.user.full_name,
        specialty_name=appointment.doctor.specialty.name,
        starts_at=appointment.starts_at.replace(tzinfo=timezone.utc)
        if appointment.starts_at.tzinfo is None
        else appointment.starts_at,
        status=appointment.status,
        consultation_fee=appointment.consultation_fee,
        reason=appointment.reason,
        created_at=appointment.created_at,
    )


def appointment_load_options():
    return (
        joinedload(Appointment.patient),
        joinedload(Appointment.doctor).joinedload(Doctor.user),
        joinedload(Appointment.doctor).joinedload(Doctor.specialty),
    )


def available_slot_starts(
    session: Session,
    doctor_id: int,
    requested_date: date,
) -> list[datetime]:
    windows = session.scalars(
        select(DoctorAvailability).where(
            DoctorAvailability.doctor_id == doctor_id,
            DoctorAvailability.day_of_week == requested_date.weekday(),
            DoctorAvailability.is_available.is_(True),
        )
    ).all()
    if not windows:
        return []

    day_start = datetime.combine(requested_date, time.min)
    day_end = day_start + timedelta(days=1)
    booked = set(
        session.scalars(
            select(Appointment.starts_at).where(
                Appointment.doctor_id == doctor_id,
                Appointment.starts_at >= day_start,
                Appointment.starts_at < day_end,
                Appointment.status != AppointmentStatus.CANCELLED,
            )
        ).all()
    )
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    slots: set[datetime] = set()
    for window in windows:
        candidate = datetime.combine(requested_date, window.start_time)
        end = datetime.combine(requested_date, window.end_time)
        interval = timedelta(minutes=window.slot_duration_minutes)
        while candidate + interval <= end:
            if candidate > now and candidate not in booked:
                slots.add(candidate)
            candidate += interval
    return sorted(slots)


def validate_status_transition(
    current: AppointmentStatus,
    target: AppointmentStatus,
) -> None:
    transitions = {
        AppointmentStatus.PENDING: {
            AppointmentStatus.CONFIRMED,
            AppointmentStatus.CANCELLED,
        },
        AppointmentStatus.CONFIRMED: {
            AppointmentStatus.CANCELLED,
            AppointmentStatus.COMPLETED,
            AppointmentStatus.NO_SHOW,
        },
        AppointmentStatus.CANCELLED: set(),
        AppointmentStatus.COMPLETED: set(),
        AppointmentStatus.NO_SHOW: set(),
    }
    if target not in transitions[current]:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Appointment cannot transition from {current.value} to {target.value}.",
        )

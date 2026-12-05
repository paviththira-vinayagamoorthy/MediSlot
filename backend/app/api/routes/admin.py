from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.api.dependencies import AdminUser
from app.core.security import hash_password
from app.database import get_db_session
from app.models.appointment import Appointment
from app.models.doctor import Doctor
from app.models.enums import AppointmentStatus, UserRole
from app.models.specialty import Specialty
from app.models.user import User
from app.schemas.clinic import (
    AdminDoctorCreate,
    AdminDoctorUpdate,
    AppointmentRead,
    AppointmentStatusUpdate,
    DoctorAdminRead,
)
from app.services.clinic import (
    appointment_load_options,
    appointment_read,
    doctor_admin_read,
    validate_status_transition,
)

router = APIRouter(prefix="/api/admin", tags=["admin"])
DatabaseSession = Annotated[Session, Depends(get_db_session)]


def _admin_doctor_statement():
    return select(Doctor).options(joinedload(Doctor.user), joinedload(Doctor.specialty))


@router.post(
    "/doctors",
    response_model=DoctorAdminRead,
    status_code=status.HTTP_201_CREATED,
)
def create_doctor(
    payload: AdminDoctorCreate,
    _: AdminUser,
    session: DatabaseSession,
) -> DoctorAdminRead:
    specialty = session.get(Specialty, payload.specialty_id)
    if specialty is None or not specialty.is_active:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Active specialty not found.")
    email = str(payload.email).casefold()
    if session.scalar(select(User.id).where(User.email == email)) is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="An account with this email already exists.")

    user = User(
        full_name=payload.full_name,
        email=email,
        phone=payload.phone,
        password_hash=hash_password(payload.password.get_secret_value()),
        role=UserRole.DOCTOR,
        is_active=True,
    )
    doctor = Doctor(
        user=user,
        specialty_id=payload.specialty_id,
        license_number=payload.license_number,
        qualifications=payload.qualifications,
        consultation_fee=payload.consultation_fee,
        bio=payload.bio,
        is_active=True,
    )
    session.add(doctor)
    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Doctor email or license number already exists.",
        ) from exc
    session.refresh(doctor)
    return doctor_admin_read(doctor)


@router.get("/doctors", response_model=list[DoctorAdminRead])
def list_admin_doctors(
    _: AdminUser,
    session: DatabaseSession,
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
) -> list[DoctorAdminRead]:
    doctors = session.scalars(
        _admin_doctor_statement().order_by(Doctor.id).offset(offset).limit(limit)
    ).all()
    return [doctor_admin_read(doctor) for doctor in doctors]


@router.patch("/doctors/{doctor_id}", response_model=DoctorAdminRead)
def update_admin_doctor(
    doctor_id: int,
    payload: AdminDoctorUpdate,
    _: AdminUser,
    session: DatabaseSession,
) -> DoctorAdminRead:
    doctor = session.scalar(
        _admin_doctor_statement()
        .where(Doctor.id == doctor_id)
        .with_for_update()
    )
    if doctor is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Doctor not found.")
    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="No changes supplied.")

    for key in ("full_name", "email", "specialty_id", "license_number", "qualifications", "consultation_fee", "is_active", "user_is_active"):
        if key in updates and updates[key] is None:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=f"{key} cannot be null.")
    if "email" in updates:
        updates["email"] = str(updates["email"]).casefold()
        duplicate = session.scalar(
            select(User.id).where(User.email == updates["email"], User.id != doctor.user_id)
        )
        if duplicate is not None:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="An account with this email already exists.")
    if "specialty_id" in updates:
        specialty = session.get(Specialty, updates["specialty_id"])
        if specialty is None or not specialty.is_active:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Active specialty not found.")

    user_fields = {"full_name", "email", "phone", "user_is_active"}
    for key, value in updates.items():
        if key == "user_is_active":
            doctor.user.is_active = value
        elif key in user_fields:
            setattr(doctor.user, key, value)
        else:
            setattr(doctor, key, value)
    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Doctor email or license number already exists.",
        ) from exc
    session.refresh(doctor)
    return doctor_admin_read(doctor)


@router.get("/appointments", response_model=list[AppointmentRead])
def list_admin_appointments(
    _: AdminUser,
    session: DatabaseSession,
    appointment_status: AppointmentStatus | None = Query(default=None, alias="status"),
    doctor_id: int | None = Query(default=None, gt=0),
    patient_id: int | None = Query(default=None, gt=0),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
) -> list[AppointmentRead]:
    statement = select(Appointment).options(*appointment_load_options())
    if appointment_status is not None:
        statement = statement.where(Appointment.status == appointment_status)
    if doctor_id is not None:
        statement = statement.where(Appointment.doctor_id == doctor_id)
    if patient_id is not None:
        statement = statement.where(Appointment.patient_id == patient_id)
    appointments = session.scalars(
        statement.order_by(Appointment.starts_at.desc()).offset(offset).limit(limit)
    ).all()
    return [appointment_read(appointment) for appointment in appointments]


@router.patch(
    "/appointments/{appointment_id}/status",
    response_model=AppointmentRead,
)
def update_admin_appointment_status(
    appointment_id: int,
    payload: AppointmentStatusUpdate,
    _: AdminUser,
    session: DatabaseSession,
) -> AppointmentRead:
    appointment = session.scalar(
        select(Appointment)
        .where(Appointment.id == appointment_id)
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

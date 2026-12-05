from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    Computed,
    CheckConstraint,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Numeric,
    String,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base
from app.models.enums import AppointmentStatus


class Appointment(Base):
    __tablename__ = "appointments"
    __table_args__ = (
        UniqueConstraint(
            "doctor_id",
            "active_slot_at",
            name="uq_appointments_doctor_active_slot",
        ),
        CheckConstraint("consultation_fee >= 0", name="nonnegative_consultation_fee"),
        Index("ix_appointments_patient_start", "patient_id", "starts_at"),
        Index("ix_appointments_doctor_start", "doctor_id", "starts_at"),
        Index("ix_appointments_status", "status"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    patient_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", name="fk_appointments_patient_id_users", ondelete="RESTRICT"),
        nullable=False,
    )
    doctor_id: Mapped[int] = mapped_column(
        ForeignKey("doctors.id", name="fk_appointments_doctor_id_doctors", ondelete="RESTRICT"),
        nullable=False,
    )
    starts_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    status: Mapped[AppointmentStatus] = mapped_column(
        Enum(
            AppointmentStatus,
            name="appointment_status",
            values_callable=lambda enum: [item.value for item in enum],
        ),
        nullable=False,
        default=AppointmentStatus.PENDING,
        server_default=text("'pending'"),
    )
    consultation_fee: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    reason: Mapped[str | None] = mapped_column(String(500))
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP"))
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=text("CURRENT_TIMESTAMP"),
        onupdate=text("CURRENT_TIMESTAMP"),
    )
    active_slot_at: Mapped[datetime | None] = mapped_column(
        DateTime,
        Computed("CASE WHEN status <> 'cancelled' THEN starts_at ELSE NULL END", persisted=True),
    )

    patient: Mapped["User"] = relationship(
        back_populates="patient_appointments",
        foreign_keys=[patient_id],
    )
    doctor: Mapped["Doctor"] = relationship(back_populates="appointments")

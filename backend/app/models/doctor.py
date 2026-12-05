from decimal import Decimal

from sqlalchemy import Boolean, CheckConstraint, ForeignKey, Index, Numeric, String, Text, UniqueConstraint, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class Doctor(Base):
    __tablename__ = "doctors"
    __table_args__ = (
        UniqueConstraint("user_id", name="uq_doctors_user_id"),
        UniqueConstraint("license_number", name="uq_doctors_license_number"),
        CheckConstraint("consultation_fee >= 0", name="nonnegative_consultation_fee"),
        Index("ix_doctors_specialty_id", "specialty_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", name="fk_doctors_user_id_users", ondelete="RESTRICT"),
        nullable=False,
    )
    specialty_id: Mapped[int] = mapped_column(
        ForeignKey("specialties.id", name="fk_doctors_specialty_id_specialties", ondelete="RESTRICT"),
        nullable=False,
    )
    license_number: Mapped[str] = mapped_column(String(80), nullable=False)
    qualifications: Mapped[str] = mapped_column(String(500), nullable=False)
    consultation_fee: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    bio: Mapped[str | None] = mapped_column(Text)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default=text("1"))

    user: Mapped["User"] = relationship(back_populates="doctor_profile")
    specialty: Mapped["Specialty"] = relationship(back_populates="doctors")
    availability: Mapped[list["DoctorAvailability"]] = relationship(
        back_populates="doctor",
        cascade="all, delete-orphan",
    )
    appointments: Mapped[list["Appointment"]] = relationship(back_populates="doctor")

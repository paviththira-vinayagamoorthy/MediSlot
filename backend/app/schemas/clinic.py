from datetime import datetime, time, timezone
from decimal import Decimal

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    SecretStr,
    field_serializer,
    field_validator,
    model_validator,
)

from app.models.enums import AppointmentStatus


class SpecialtyRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    slug: str
    description: str | None


class DoctorPublicRead(BaseModel):
    id: int
    full_name: str
    specialty_id: int
    specialty_name: str
    specialty_slug: str
    license_number: str
    qualifications: str
    consultation_fee: Decimal
    bio: str | None


class DoctorAdminRead(DoctorPublicRead):
    email: EmailStr
    phone: str | None
    is_active: bool
    user_is_active: bool


class AdminDoctorCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    full_name: str = Field(min_length=1, max_length=160)
    email: EmailStr
    phone: str | None = Field(default=None, max_length=32)
    password: SecretStr = Field(min_length=12, max_length=128)
    specialty_id: int = Field(gt=0)
    license_number: str = Field(min_length=1, max_length=80)
    qualifications: str = Field(min_length=1, max_length=500)
    consultation_fee: Decimal = Field(ge=Decimal("0"), max_digits=10, decimal_places=2)
    bio: str | None = Field(default=None, max_length=65535)


class AdminDoctorUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    full_name: str | None = Field(default=None, min_length=1, max_length=160)
    email: EmailStr | None = None
    phone: str | None = Field(default=None, max_length=32)
    specialty_id: int | None = Field(default=None, gt=0)
    license_number: str | None = Field(default=None, min_length=1, max_length=80)
    qualifications: str | None = Field(default=None, min_length=1, max_length=500)
    consultation_fee: Decimal | None = Field(
        default=None,
        ge=Decimal("0"),
        max_digits=10,
        decimal_places=2,
    )
    bio: str | None = Field(default=None, max_length=65535)
    is_active: bool | None = None
    user_is_active: bool | None = None


class AvailabilityCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    day_of_week: int = Field(ge=0, le=6)
    start_time: time
    end_time: time
    slot_duration_minutes: int = Field(default=30, ge=5, le=240)
    is_available: bool = True

    @field_validator("start_time", "end_time")
    @classmethod
    def require_utc_wall_time(cls, value: time) -> time:
        if value.tzinfo is not None:
            raise ValueError("Availability times must be UTC wall times without an offset.")
        return value

    @model_validator(mode="after")
    def validate_time_range(self) -> "AvailabilityCreate":
        if self.start_time >= self.end_time:
            raise ValueError("start_time must be earlier than end_time.")
        return self


class AvailabilityUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    day_of_week: int | None = Field(default=None, ge=0, le=6)
    start_time: time | None = None
    end_time: time | None = None
    slot_duration_minutes: int | None = Field(default=None, ge=5, le=240)
    is_available: bool | None = None

    @field_validator("start_time", "end_time")
    @classmethod
    def require_utc_wall_time(cls, value: time | None) -> time | None:
        if value is not None and value.tzinfo is not None:
            raise ValueError("Availability times must be UTC wall times without an offset.")
        return value


class AvailabilityRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    doctor_id: int
    day_of_week: int
    start_time: time
    end_time: time
    slot_duration_minutes: int
    is_available: bool


class AppointmentCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    doctor_id: int = Field(gt=0)
    starts_at: datetime
    reason: str | None = Field(default=None, max_length=500)

    @field_validator("starts_at")
    @classmethod
    def normalize_utc_start(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("starts_at must include a UTC offset.")
        return value.astimezone(timezone.utc).replace(tzinfo=None)


class AppointmentStatusUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: AppointmentStatus


class AvailableSlotRead(BaseModel):
    starts_at: datetime

    @field_serializer("starts_at")
    def serialize_starts_at(self, value: datetime) -> datetime:
        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc)


class AppointmentRead(BaseModel):
    id: int
    patient_id: int
    patient_name: str
    doctor_id: int
    doctor_name: str
    specialty_name: str
    starts_at: datetime
    status: AppointmentStatus
    consultation_fee: Decimal
    reason: str | None
    created_at: datetime

    @field_serializer("starts_at")
    def serialize_starts_at(self, value: datetime) -> datetime:
        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc)

import enum
from datetime import datetime
from typing import TYPE_CHECKING, Optional
from sqlalchemy import String, Boolean, DateTime, Enum, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base

if TYPE_CHECKING:
    from app.models.clinic import Clinic
    from app.models.patient import Patient


class UserRole(str, enum.Enum):
    PATIENT = "PATIENT"
    STAFF = "STAFF"
    ADMIN = "ADMIN"
    DOCTOR = "DOCTOR"
    CLINIC_OWNER = "CLINIC_OWNER"
    PLATFORM_ADMIN = "PLATFORM_ADMIN"



class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    clinic_id: Mapped[Optional[int]] = mapped_column(ForeignKey("clinics.id", ondelete="CASCADE"), nullable=True, index=True)
    email: Mapped[str] = mapped_column(String(255), index=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[UserRole] = mapped_column(Enum(UserRole), default=UserRole.PATIENT, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # Relationships
    clinic: Mapped[Optional["Clinic"]] = relationship("Clinic", back_populates="users")
    patient_profile: Mapped[Optional["Patient"]] = relationship("Patient", back_populates="user", uselist=False, cascade="all, delete-orphan", foreign_keys="[Patient.user_id]")
    doctor_profile: Mapped[Optional["Doctor"]] = relationship("Doctor", back_populates="user", uselist=False)



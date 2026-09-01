import enum
from datetime import datetime
from typing import TYPE_CHECKING, Optional
from sqlalchemy import String, DateTime, Enum, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base

if TYPE_CHECKING:
    from app.models.patient import Patient
    from app.models.doctor import Doctor
    from app.models.service import Service
    from app.models.user import User
    from app.models.treatment_room import TreatmentRoom


class AppointmentStatus(str, enum.Enum):
    PENDING = "PENDING"
    CONFIRMED = "CONFIRMED"
    ARRIVED = "ARRIVED"
    WAITING = "WAITING"
    IN_TREATMENT = "IN_TREATMENT"
    COMPLETED = "COMPLETED"
    NO_SHOW = "NO_SHOW"
    CANCELLED = "CANCELLED"


class CancellationReason(str, enum.Enum):
    PATIENT_REQUEST = "PATIENT_REQUEST"
    DOCTOR_UNAVAILABLE = "DOCTOR_UNAVAILABLE"
    CLINIC_REQUEST = "CLINIC_REQUEST"
    PAYMENT_ISSUE = "PAYMENT_ISSUE"
    DUPLICATE = "DUPLICATE"
    OTHER = "OTHER"


class Appointment(Base):
    __tablename__ = "appointments"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    clinic_id: Mapped[int] = mapped_column(ForeignKey("clinics.id", ondelete="CASCADE"), nullable=False, index=True)
    patient_id: Mapped[int] = mapped_column(ForeignKey("patients.id", ondelete="CASCADE"), nullable=False, index=True)
    doctor_id: Mapped[int] = mapped_column(ForeignKey("doctors.id", ondelete="CASCADE"), nullable=False, index=True)
    service_id: Mapped[int] = mapped_column(ForeignKey("services.id", ondelete="CASCADE"), nullable=False, index=True)
    start_datetime: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    end_datetime: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    status: Mapped[AppointmentStatus] = mapped_column(
        Enum(AppointmentStatus), default=AppointmentStatus.PENDING, nullable=False, index=True
    )
    notes: Mapped[Optional[str]] = mapped_column(String(1000), nullable=True)
    
    # Phase 15 Operational Fields & Timestamps
    treatment_room_id: Mapped[Optional[int]] = mapped_column(ForeignKey("treatment_rooms.id", ondelete="SET NULL"), nullable=True, index=True)
    arrived_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    checked_in_by_user_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    arrival_note: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    waiting_started_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    treatment_started_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    
    # Cancellation Metadata
    cancelled_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    cancellation_reason: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    cancelled_by_user_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    cancelled_by_role: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)

    # Reschedule Metadata
    rescheduled_from_appointment_id: Mapped[Optional[int]] = mapped_column(ForeignKey("appointments.id", ondelete="SET NULL"), nullable=True)
    reschedule_reason: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    rescheduled_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    rescheduled_by_user_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)

    # Admin Override Metadata
    is_admin_override: Mapped[bool] = mapped_column(default=False, nullable=False)
    override_reason: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)

    # No-Show Metadata
    no_show_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    no_show_note: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    marked_no_show_by_user_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)


    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # Relationships
    patient: Mapped["Patient"] = relationship("Patient", back_populates="appointments")
    doctor: Mapped["Doctor"] = relationship("Doctor", back_populates="appointments")
    service: Mapped["Service"] = relationship("Service", back_populates="appointments")
    treatment_room: Mapped[Optional["TreatmentRoom"]] = relationship("TreatmentRoom", back_populates="appointments")
    checked_in_by_user: Mapped[Optional["User"]] = relationship("User", foreign_keys=[checked_in_by_user_id])

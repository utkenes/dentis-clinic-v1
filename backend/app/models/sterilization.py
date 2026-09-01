import enum
from datetime import datetime
from typing import TYPE_CHECKING, Optional, List
from sqlalchemy import String, Text, DateTime, ForeignKey, Boolean, Enum as SQLEnum, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base

if TYPE_CHECKING:
    from app.models.clinic import Clinic
    from app.models.patient import Patient
    from app.models.doctor import Doctor
    from app.models.appointment import Appointment
    from app.models.clinical import ClinicalProcedure
    from app.models.user import User


class InstrumentSetStatus(str, enum.Enum):
    STERILE_READY = "STERILE_READY"
    IN_USE = "IN_USE"
    USED_DIRTY = "USED_DIRTY"
    AWAITING_STERILIZATION = "AWAITING_STERILIZATION"
    STERILIZING = "STERILIZING"
    OUT_OF_SERVICE = "OUT_OF_SERVICE"


class SterilizationCycleStatus(str, enum.Enum):
    PLANNED = "PLANNED"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


class InstrumentSet(Base):
    """
    Reusable instrument kit/set tracking.
    """
    __tablename__ = "instrument_sets"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    clinic_id: Mapped[int] = mapped_column(ForeignKey("clinics.id", ondelete="CASCADE"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    code: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    set_type: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    status: Mapped[InstrumentSetStatus] = mapped_column(
        SQLEnum(InstrumentSetStatus, name="instrumentsetstatus"),
        default=InstrumentSetStatus.AWAITING_STERILIZATION,
        nullable=False,
        index=True,
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    # Relationships
    clinic: Mapped["Clinic"] = relationship("Clinic")
    usages: Mapped[List["InstrumentSetUsage"]] = relationship("InstrumentSetUsage", back_populates="instrument_set")
    cycle_items: Mapped[List["SterilizationCycleItem"]] = relationship("SterilizationCycleItem", back_populates="instrument_set")


class InstrumentSetUsage(Base):
    """
    Traceability record of an instrument set used during patient treatment.
    """
    __tablename__ = "instrument_set_usages"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    clinic_id: Mapped[int] = mapped_column(ForeignKey("clinics.id", ondelete="CASCADE"), nullable=False, index=True)
    instrument_set_id: Mapped[int] = mapped_column(ForeignKey("instrument_sets.id", ondelete="CASCADE"), nullable=False, index=True)
    patient_id: Mapped[int] = mapped_column(ForeignKey("patients.id", ondelete="CASCADE"), nullable=False, index=True)
    appointment_id: Mapped[int] = mapped_column(ForeignKey("appointments.id", ondelete="CASCADE"), nullable=False, index=True)
    procedure_id: Mapped[Optional[int]] = mapped_column(ForeignKey("clinical_procedures.id", ondelete="SET NULL"), nullable=True, index=True)
    used_by_doctor_id: Mapped[Optional[int]] = mapped_column(ForeignKey("doctors.id", ondelete="SET NULL"), nullable=True, index=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_by_user_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    # Relationships
    clinic: Mapped["Clinic"] = relationship("Clinic")
    instrument_set: Mapped["InstrumentSet"] = relationship("InstrumentSet", back_populates="usages")
    patient: Mapped["Patient"] = relationship("Patient")
    appointment: Mapped["Appointment"] = relationship("Appointment")
    procedure: Mapped[Optional["ClinicalProcedure"]] = relationship("ClinicalProcedure")
    used_by_doctor: Mapped[Optional["Doctor"]] = relationship("Doctor")
    created_by_user: Mapped[Optional["User"]] = relationship("User")


class SterilizationCycle(Base):
    """
    Sterilization autoclave batch run.
    """
    __tablename__ = "sterilization_cycles"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    clinic_id: Mapped[int] = mapped_column(ForeignKey("clinics.id", ondelete="CASCADE"), nullable=False, index=True)
    cycle_code: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    device_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[SterilizationCycleStatus] = mapped_column(
        SQLEnum(SterilizationCycleStatus, name="sterilizationcyclestatus"),
        default=SterilizationCycleStatus.PLANNED,
        nullable=False,
        index=True,
    )
    created_by_user_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    verified_by_user_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    # Relationships
    clinic: Mapped["Clinic"] = relationship("Clinic")
    items: Mapped[List["SterilizationCycleItem"]] = relationship(
        "SterilizationCycleItem", back_populates="sterilization_cycle", cascade="all, delete-orphan"
    )
    created_by_user: Mapped[Optional["User"]] = relationship("User", foreign_keys=[created_by_user_id])
    verified_by_user: Mapped[Optional["User"]] = relationship("User", foreign_keys=[verified_by_user_id])


class SterilizationCycleItem(Base):
    """
    Join table linking an instrument set to a sterilization cycle.
    """
    __tablename__ = "sterilization_cycle_items"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    clinic_id: Mapped[int] = mapped_column(ForeignKey("clinics.id", ondelete="CASCADE"), nullable=False, index=True)
    sterilization_cycle_id: Mapped[int] = mapped_column(ForeignKey("sterilization_cycles.id", ondelete="CASCADE"), nullable=False, index=True)
    instrument_set_id: Mapped[int] = mapped_column(ForeignKey("instrument_sets.id", ondelete="CASCADE"), nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    # Relationships
    clinic: Mapped["Clinic"] = relationship("Clinic")
    sterilization_cycle: Mapped["SterilizationCycle"] = relationship("SterilizationCycle", back_populates="items")
    instrument_set: Mapped["InstrumentSet"] = relationship("InstrumentSet", back_populates="cycle_items")

import enum
from datetime import datetime, date
from typing import TYPE_CHECKING, Optional
from sqlalchemy import String, Text, DateTime, Date, ForeignKey, Enum as SQLEnum, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base

if TYPE_CHECKING:
    from app.models.clinic import Clinic
    from app.models.patient import Patient
    from app.models.doctor import Doctor
    from app.models.appointment import Appointment
    from app.models.clinical import ClinicalProcedure
    from app.models.dental_lab import LabJob
    from app.models.user import User


class RecallType(str, enum.Enum):
    ROUTINE_CHECKUP = "ROUTINE_CHECKUP"
    POST_EXTRACTION = "POST_EXTRACTION"
    POST_IMPLANT = "POST_IMPLANT"
    SUTURE_REMOVAL = "SUTURE_REMOVAL"
    ROOT_CANAL_FOLLOWUP = "ROOT_CANAL_FOLLOWUP"
    PERIODONTAL_REVIEW = "PERIODONTAL_REVIEW"
    PROSTHETIC_TRIAL = "PROSTHETIC_TRIAL"
    PROSTHETIC_CONTROL = "PROSTHETIC_CONTROL"
    HYGIENE_RECALL = "HYGIENE_RECALL"
    CUSTOM = "CUSTOM"


class RecallStatus(str, enum.Enum):
    OPEN = "OPEN"
    CONTACTED = "CONTACTED"
    SCHEDULED = "SCHEDULED"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"


class TaskStatus(str, enum.Enum):
    OPEN = "OPEN"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"


class PriorityLevel(str, enum.Enum):
    LOW = "LOW"
    NORMAL = "NORMAL"
    HIGH = "HIGH"
    URGENT = "URGENT"


class Recall(Base):
    """
    Patient Recall / Follow-up milestone tracking.
    When status == SCHEDULED, appointment_id must be linked.
    """
    __tablename__ = "recalls"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    clinic_id: Mapped[int] = mapped_column(ForeignKey("clinics.id", ondelete="CASCADE"), nullable=False, index=True)
    patient_id: Mapped[int] = mapped_column(ForeignKey("patients.id", ondelete="CASCADE"), nullable=False, index=True)
    doctor_id: Mapped[Optional[int]] = mapped_column(ForeignKey("doctors.id", ondelete="SET NULL"), nullable=True, index=True)
    source_appointment_id: Mapped[Optional[int]] = mapped_column(ForeignKey("appointments.id", ondelete="SET NULL"), nullable=True, index=True)
    source_procedure_id: Mapped[Optional[int]] = mapped_column(ForeignKey("clinical_procedures.id", ondelete="SET NULL"), nullable=True, index=True)
    appointment_id: Mapped[Optional[int]] = mapped_column(ForeignKey("appointments.id", ondelete="SET NULL"), nullable=True, index=True)
    recall_type: Mapped[RecallType] = mapped_column(
        SQLEnum(RecallType, name="recalltype"),
        default=RecallType.ROUTINE_CHECKUP,
        nullable=False,
        index=True,
    )
    due_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    status: Mapped[RecallStatus] = mapped_column(
        SQLEnum(RecallStatus, name="recallstatus"),
        default=RecallStatus.OPEN,
        nullable=False,
        index=True,
    )
    priority: Mapped[PriorityLevel] = mapped_column(
        SQLEnum(PriorityLevel, name="prioritylevel"),
        default=PriorityLevel.NORMAL,
        nullable=False,
    )
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_by_user_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_by_user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    # Relationships
    clinic: Mapped["Clinic"] = relationship("Clinic")
    patient: Mapped["Patient"] = relationship("Patient")
    doctor: Mapped[Optional["Doctor"]] = relationship("Doctor")
    source_appointment: Mapped[Optional["Appointment"]] = relationship("Appointment", foreign_keys=[source_appointment_id])
    source_procedure: Mapped[Optional["ClinicalProcedure"]] = relationship("ClinicalProcedure")
    appointment: Mapped[Optional["Appointment"]] = relationship("Appointment", foreign_keys=[appointment_id])
    created_by_user: Mapped["User"] = relationship("User", foreign_keys=[created_by_user_id])
    completed_by_user: Mapped[Optional["User"]] = relationship("User", foreign_keys=[completed_by_user_id])


class ClinicalTask(Base):
    """
    Lightweight clinical and operational task for clinic staff/doctors.
    Cannot be assigned to PATIENT role users.
    """
    __tablename__ = "clinical_tasks"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    clinic_id: Mapped[int] = mapped_column(ForeignKey("clinics.id", ondelete="CASCADE"), nullable=False, index=True)
    patient_id: Mapped[Optional[int]] = mapped_column(ForeignKey("patients.id", ondelete="CASCADE"), nullable=True, index=True)
    appointment_id: Mapped[Optional[int]] = mapped_column(ForeignKey("appointments.id", ondelete="SET NULL"), nullable=True, index=True)
    doctor_id: Mapped[Optional[int]] = mapped_column(ForeignKey("doctors.id", ondelete="SET NULL"), nullable=True, index=True)
    lab_job_id: Mapped[Optional[int]] = mapped_column(ForeignKey("lab_jobs.id", ondelete="SET NULL"), nullable=True, index=True)
    assigned_user_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    status: Mapped[TaskStatus] = mapped_column(
        SQLEnum(TaskStatus, name="taskstatus"),
        default=TaskStatus.OPEN,
        nullable=False,
        index=True,
    )
    priority: Mapped[PriorityLevel] = mapped_column(
        SQLEnum(PriorityLevel, name="prioritylevel"),
        default=PriorityLevel.NORMAL,
        nullable=False,
    )
    due_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True, index=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_by_user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    # Relationships
    clinic: Mapped["Clinic"] = relationship("Clinic")
    patient: Mapped[Optional["Patient"]] = relationship("Patient")
    appointment: Mapped[Optional["Appointment"]] = relationship("Appointment")
    doctor: Mapped[Optional["Doctor"]] = relationship("Doctor")
    lab_job: Mapped[Optional["LabJob"]] = relationship("LabJob")
    assigned_user: Mapped[Optional["User"]] = relationship("User", foreign_keys=[assigned_user_id])
    created_by_user: Mapped["User"] = relationship("User", foreign_keys=[created_by_user_id])

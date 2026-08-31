import enum
from datetime import datetime, date
from typing import TYPE_CHECKING, Optional
from sqlalchemy import String, Text, DateTime, Date, ForeignKey, Boolean, Enum as SQLEnum, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base

if TYPE_CHECKING:
    from app.models.clinic import Clinic
    from app.models.patient import Patient
    from app.models.doctor import Doctor
    from app.models.appointment import Appointment
    from app.models.clinical import TreatmentPlan, ClinicalProcedure
    from app.models.user import User


class LabJobType(str, enum.Enum):
    CROWN = "CROWN"
    BRIDGE = "BRIDGE"
    VENEER = "VENEER"
    DENTURE = "DENTURE"
    PARTIAL_DENTURE = "PARTIAL_DENTURE"
    IMPLANT_PROSTHESIS = "IMPLANT_PROSTHESIS"
    INLAY_ONLAY = "INLAY_ONLAY"
    NIGHT_GUARD = "NIGHT_GUARD"
    RETAINER = "RETAINER"
    OTHER = "OTHER"


class LabJobStatus(str, enum.Enum):
    DRAFT = "DRAFT"
    READY_TO_SEND = "READY_TO_SEND"
    SENT_TO_LAB = "SENT_TO_LAB"
    IN_PROGRESS = "IN_PROGRESS"
    RETURNED_TO_CLINIC = "RETURNED_TO_CLINIC"
    QUALITY_CHECK = "QUALITY_CHECK"
    READY_FOR_PATIENT = "READY_FOR_PATIENT"
    DELIVERED = "DELIVERED"
    REWORK_REQUIRED = "REWORK_REQUIRED"
    CANCELLED = "CANCELLED"


class DentalLab(Base):
    """
    Clinic-level Dental Laboratory directory record.
    Soft-deactivatable via is_active = False.
    """
    __tablename__ = "dental_labs"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    clinic_id: Mapped[int] = mapped_column(ForeignKey("clinics.id", ondelete="CASCADE"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    contact_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    phone: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    address: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    # Relationships
    clinic: Mapped["Clinic"] = relationship("Clinic")


class LabJob(Base):
    """
    Dental Lab case job tracking with state machine lifecycle.
    """
    __tablename__ = "lab_jobs"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    clinic_id: Mapped[int] = mapped_column(ForeignKey("clinics.id", ondelete="CASCADE"), nullable=False, index=True)
    patient_id: Mapped[int] = mapped_column(ForeignKey("patients.id", ondelete="CASCADE"), nullable=False, index=True)
    doctor_id: Mapped[int] = mapped_column(ForeignKey("doctors.id", ondelete="RESTRICT"), nullable=False, index=True)
    appointment_id: Mapped[Optional[int]] = mapped_column(ForeignKey("appointments.id", ondelete="SET NULL"), nullable=True, index=True)
    treatment_plan_id: Mapped[Optional[int]] = mapped_column(ForeignKey("treatment_plans.id", ondelete="SET NULL"), nullable=True, index=True)
    procedure_id: Mapped[Optional[int]] = mapped_column(ForeignKey("clinical_procedures.id", ondelete="SET NULL"), nullable=True, index=True)
    lab_id: Mapped[Optional[int]] = mapped_column(ForeignKey("dental_labs.id", ondelete="SET NULL"), nullable=True, index=True)
    job_type: Mapped[LabJobType] = mapped_column(
        SQLEnum(LabJobType, name="labjobtype"),
        nullable=False,
        index=True,
    )
    status: Mapped[LabJobStatus] = mapped_column(
        SQLEnum(LabJobStatus, name="labjobstatus"),
        default=LabJobStatus.DRAFT,
        nullable=False,
        index=True,
    )
    tooth_numbers: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)  # e.g., "11,12" or "FDI 46"
    material: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)  # e.g., "Zirconia", "E-max"
    shade: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)  # e.g., "A2", "BL2"
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    sent_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    expected_return_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True, index=True)
    returned_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    delivered_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_by_user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    # Relationships
    clinic: Mapped["Clinic"] = relationship("Clinic")
    patient: Mapped["Patient"] = relationship("Patient")
    doctor: Mapped["Doctor"] = relationship("Doctor")
    appointment: Mapped[Optional["Appointment"]] = relationship("Appointment")
    treatment_plan: Mapped[Optional["TreatmentPlan"]] = relationship("TreatmentPlan")
    procedure: Mapped[Optional["ClinicalProcedure"]] = relationship("ClinicalProcedure")
    lab: Mapped[Optional["DentalLab"]] = relationship("DentalLab")
    created_by_user: Mapped["User"] = relationship("User")

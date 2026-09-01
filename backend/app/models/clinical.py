from datetime import datetime
from typing import TYPE_CHECKING, List, Optional
from sqlalchemy import String, Text, DateTime, ForeignKey, Integer, Numeric, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base

if TYPE_CHECKING:
    from app.models.clinic import Clinic
    from app.models.patient import Patient
    from app.models.user import User
    from app.models.service import Service
    from app.models.doctor import Doctor
    from app.models.appointment import Appointment


class ClinicalRecord(Base):
    """
    Root patient clinical record per clinic.
    Unique constraint on (clinic_id, patient_id).
    """
    __tablename__ = "clinical_records"
    __table_args__ = (
        UniqueConstraint("clinic_id", "patient_id", name="uq_clinical_records_clinic_patient"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    clinic_id: Mapped[int] = mapped_column(ForeignKey("clinics.id", ondelete="CASCADE"), nullable=False, index=True)
    patient_id: Mapped[int] = mapped_column(ForeignKey("patients.id", ondelete="CASCADE"), nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    # Relationships
    clinic: Mapped["Clinic"] = relationship("Clinic")
    patient: Mapped["Patient"] = relationship("Patient")
    tooth_findings: Mapped[List["ToothFinding"]] = relationship("ToothFinding", back_populates="clinical_record", cascade="all, delete-orphan")
    treatment_plans: Mapped[List["TreatmentPlan"]] = relationship("TreatmentPlan", back_populates="clinical_record", cascade="all, delete-orphan")
    clinical_procedures: Mapped[List["ClinicalProcedure"]] = relationship("ClinicalProcedure", back_populates="clinical_record", cascade="all, delete-orphan")
    clinical_notes: Mapped[List["ClinicalNote"]] = relationship("ClinicalNote", back_populates="clinical_record", cascade="all, delete-orphan")


class ToothFinding(Base):
    """
    Tooth-level clinical findings for an odontogram (FDI tooth notation).
    """
    __tablename__ = "tooth_findings"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    clinic_id: Mapped[int] = mapped_column(ForeignKey("clinics.id", ondelete="CASCADE"), nullable=False, index=True)
    patient_id: Mapped[int] = mapped_column(ForeignKey("patients.id", ondelete="CASCADE"), nullable=False, index=True)
    clinical_record_id: Mapped[int] = mapped_column(ForeignKey("clinical_records.id", ondelete="CASCADE"), nullable=False, index=True)
    tooth_number: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    finding_type: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    surface: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(30), server_default="ACTIVE", nullable=False)
    created_by_user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    # Relationships
    clinical_record: Mapped["ClinicalRecord"] = relationship("ClinicalRecord", back_populates="tooth_findings")
    created_by_user: Mapped["User"] = relationship("User")


class TreatmentPlan(Base):
    """
    Dental treatment plan for a patient.
    Statuses: DRAFT, ACTIVE, COMPLETED, CANCELLED.
    """
    __tablename__ = "treatment_plans"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    clinic_id: Mapped[int] = mapped_column(ForeignKey("clinics.id", ondelete="CASCADE"), nullable=False, index=True)
    patient_id: Mapped[int] = mapped_column(ForeignKey("patients.id", ondelete="CASCADE"), nullable=False, index=True)
    clinical_record_id: Mapped[int] = mapped_column(ForeignKey("clinical_records.id", ondelete="CASCADE"), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(30), server_default="DRAFT", nullable=False, index=True)
    created_by_user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    # Relationships
    clinical_record: Mapped["ClinicalRecord"] = relationship("ClinicalRecord", back_populates="treatment_plans")
    created_by_user: Mapped["User"] = relationship("User")
    items: Mapped[List["TreatmentPlanItem"]] = relationship("TreatmentPlanItem", back_populates="treatment_plan", cascade="all, delete-orphan")


class TreatmentPlanItem(Base):
    """
    Item within a dental treatment plan.
    Statuses: PLANNED, APPROVED, IN_PROGRESS, COMPLETED, CANCELLED.
    """
    __tablename__ = "treatment_plan_items"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    clinic_id: Mapped[int] = mapped_column(ForeignKey("clinics.id", ondelete="CASCADE"), nullable=False, index=True)
    treatment_plan_id: Mapped[int] = mapped_column(ForeignKey("treatment_plans.id", ondelete="CASCADE"), nullable=False, index=True)
    tooth_number: Mapped[Optional[int]] = mapped_column(Integer, nullable=True, index=True)
    service_id: Mapped[Optional[int]] = mapped_column(ForeignKey("services.id", ondelete="SET NULL"), nullable=True)
    procedure_name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(30), server_default="PLANNED", nullable=False, index=True)
    estimated_cost: Mapped[Optional[float]] = mapped_column(Numeric(10, 2), nullable=True)
    sequence_order: Mapped[int] = mapped_column(Integer, server_default="1", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    # Relationships
    treatment_plan: Mapped["TreatmentPlan"] = relationship("TreatmentPlan", back_populates="items")
    service: Mapped[Optional["Service"]] = relationship("Service")
    procedures: Mapped[List["ClinicalProcedure"]] = relationship("ClinicalProcedure", back_populates="treatment_plan_item")


class ClinicalProcedure(Base):
    """
    Historical clinical record of work actually performed on a patient.
    """
    __tablename__ = "clinical_procedures"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    clinic_id: Mapped[int] = mapped_column(ForeignKey("clinics.id", ondelete="CASCADE"), nullable=False, index=True)
    patient_id: Mapped[int] = mapped_column(ForeignKey("patients.id", ondelete="CASCADE"), nullable=False, index=True)
    clinical_record_id: Mapped[int] = mapped_column(ForeignKey("clinical_records.id", ondelete="CASCADE"), nullable=False, index=True)
    treatment_plan_item_id: Mapped[Optional[int]] = mapped_column(ForeignKey("treatment_plan_items.id", ondelete="SET NULL"), nullable=True, index=True)
    appointment_id: Mapped[Optional[int]] = mapped_column(ForeignKey("appointments.id", ondelete="SET NULL"), nullable=True)
    doctor_id: Mapped[Optional[int]] = mapped_column(ForeignKey("doctors.id", ondelete="SET NULL"), nullable=True)
    tooth_number: Mapped[Optional[int]] = mapped_column(Integer, nullable=True, index=True)
    service_id: Mapped[Optional[int]] = mapped_column(ForeignKey("services.id", ondelete="SET NULL"), nullable=True)
    procedure_name: Mapped[str] = mapped_column(String(255), nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    performed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    performed_by_user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    # Relationships
    clinical_record: Mapped["ClinicalRecord"] = relationship("ClinicalRecord", back_populates="clinical_procedures")
    treatment_plan_item: Mapped[Optional["TreatmentPlanItem"]] = relationship("TreatmentPlanItem", back_populates="procedures")
    performed_by_user: Mapped["User"] = relationship("User")


class ClinicalNote(Base):
    """
    Clinical notes written by doctors/staff.
    Types: GENERAL, EXAMINATION, DIAGNOSIS, TREATMENT, FOLLOW_UP.
    """
    __tablename__ = "clinical_notes"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    clinic_id: Mapped[int] = mapped_column(ForeignKey("clinics.id", ondelete="CASCADE"), nullable=False, index=True)
    patient_id: Mapped[int] = mapped_column(ForeignKey("patients.id", ondelete="CASCADE"), nullable=False, index=True)
    clinical_record_id: Mapped[int] = mapped_column(ForeignKey("clinical_records.id", ondelete="CASCADE"), nullable=False, index=True)
    author_user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    note_type: Mapped[str] = mapped_column(String(50), server_default="GENERAL", nullable=False, index=True)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    is_finalized: Mapped[bool] = mapped_column(default=False, nullable=False, index=True)
    finalized_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    finalized_by_user_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    # Relationships
    clinical_record: Mapped["ClinicalRecord"] = relationship("ClinicalRecord", back_populates="clinical_notes")
    author_user: Mapped["User"] = relationship("User", foreign_keys=[author_user_id])
    finalized_by_user: Mapped[Optional["User"]] = relationship("User", foreign_keys=[finalized_by_user_id])
    amendments: Mapped[List["ClinicalNoteAmendment"]] = relationship("ClinicalNoteAmendment", back_populates="clinical_note", cascade="all, delete-orphan")


class ClinicalNoteAmendment(Base):
    """
    Append-only amendments for finalized clinical notes.
    """
    __tablename__ = "clinical_note_amendments"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    clinic_id: Mapped[int] = mapped_column(ForeignKey("clinics.id", ondelete="CASCADE"), nullable=False, index=True)
    clinical_note_id: Mapped[int] = mapped_column(ForeignKey("clinical_notes.id", ondelete="CASCADE"), nullable=False, index=True)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    reason: Mapped[str] = mapped_column(String(500), nullable=False)
    created_by_user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    # Relationships
    clinical_note: Mapped["ClinicalNote"] = relationship("ClinicalNote", back_populates="amendments")
    created_by_user: Mapped["User"] = relationship("User")


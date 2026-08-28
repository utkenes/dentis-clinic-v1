import enum
from datetime import datetime
from typing import TYPE_CHECKING, Optional
from sqlalchemy import String, Text, DateTime, ForeignKey, Integer, Boolean, Enum, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base

if TYPE_CHECKING:
    from app.models.clinic import Clinic
    from app.models.patient import Patient
    from app.models.appointment import Appointment
    from app.models.doctor import Doctor
    from app.models.user import User


class DocumentType(str, enum.Enum):
    PANORAMIC_XRAY = "PANORAMIC_XRAY"
    PERIAPICAL_XRAY = "PERIAPICAL_XRAY"
    BITEWING_XRAY = "BITEWING_XRAY"
    CBCT = "CBCT"
    INTRAORAL_PHOTO = "INTRAORAL_PHOTO"
    EXTRAORAL_PHOTO = "EXTRAORAL_PHOTO"
    LAB_REPORT = "LAB_REPORT"
    MEDICAL_REPORT = "MEDICAL_REPORT"
    REFERRAL = "REFERRAL"
    PRESCRIPTION_DOCUMENT = "PRESCRIPTION_DOCUMENT"
    CONSENT_DOCUMENT = "CONSENT_DOCUMENT"
    OTHER = "OTHER"


class ClinicalDocument(Base):
    """
    Clinical document and X-ray record storage model.
    Note: patient_visible defaults to False per security directives.
    Stores checksum_sha256 for file integrity verification.
    """
    __tablename__ = "clinical_documents"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    clinic_id: Mapped[int] = mapped_column(ForeignKey("clinics.id", ondelete="CASCADE"), nullable=False, index=True)
    patient_id: Mapped[int] = mapped_column(ForeignKey("patients.id", ondelete="CASCADE"), nullable=False, index=True)
    appointment_id: Mapped[Optional[int]] = mapped_column(ForeignKey("appointments.id", ondelete="SET NULL"), nullable=True, index=True)
    doctor_id: Mapped[Optional[int]] = mapped_column(ForeignKey("doctors.id", ondelete="SET NULL"), nullable=True, index=True)
    uploaded_by_user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)

    document_type: Mapped[DocumentType] = mapped_column(
        Enum(DocumentType, name="documenttype"),
        nullable=False,
        index=True,
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    file_name: Mapped[str] = mapped_column(String(255), nullable=False)
    storage_key: Mapped[str] = mapped_column(String(500), nullable=False, unique=True)
    mime_type: Mapped[str] = mapped_column(String(100), nullable=False)
    file_size: Mapped[int] = mapped_column(Integer, nullable=False)
    checksum_sha256: Mapped[str] = mapped_column(String(64), nullable=False)

    document_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    patient_visible: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    tooth_number: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    is_deleted: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    # Relationships
    clinic: Mapped["Clinic"] = relationship("Clinic")
    patient: Mapped["Patient"] = relationship("Patient")
    appointment: Mapped[Optional["Appointment"]] = relationship("Appointment")
    doctor: Mapped[Optional["Doctor"]] = relationship("Doctor")
    uploaded_by_user: Mapped["User"] = relationship("User")

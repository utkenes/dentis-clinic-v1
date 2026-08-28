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
    from app.models.user import User


class ConsentType(str, enum.Enum):
    GENERAL_TREATMENT_CONSENT = "GENERAL_TREATMENT_CONSENT"
    EXTRACTION_CONSENT = "EXTRACTION_CONSENT"
    IMPLANT_CONSENT = "IMPLANT_CONSENT"
    SURGERY_CONSENT = "SURGERY_CONSENT"
    ROOT_CANAL_CONSENT = "ROOT_CANAL_CONSENT"
    ORTHODONTIC_CONSENT = "ORTHODONTIC_CONSENT"
    DATA_PRIVACY_CONSENT = "DATA_PRIVACY_CONSENT"
    PHOTO_CONSENT = "PHOTO_CONSENT"
    CUSTOM = "CUSTOM"


class ConsentStatus(str, enum.Enum):
    PENDING = "PENDING"
    ACCEPTED = "ACCEPTED"
    DECLINED = "DECLINED"
    REVOKED = "REVOKED"


class ConsentTemplate(Base):
    """
    Clinic consent form templates with version tracking.
    """
    __tablename__ = "consent_templates"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    clinic_id: Mapped[int] = mapped_column(ForeignKey("clinics.id", ondelete="CASCADE"), nullable=False, index=True)

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    consent_type: Mapped[ConsentType] = mapped_column(
        Enum(ConsentType, name="consenttype"),
        nullable=False,
        index=True,
    )
    content: Mapped[str] = mapped_column(Text, nullable=False)
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    # Relationships
    clinic: Mapped["Clinic"] = relationship("Clinic")


class PatientConsent(Base):
    """
    Patient signed consent record.
    Captures an immutable snapshot of template content, accepted_by_user_id, and decision_metadata.
    """
    __tablename__ = "patient_consents"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    clinic_id: Mapped[int] = mapped_column(ForeignKey("clinics.id", ondelete="CASCADE"), nullable=False, index=True)
    patient_id: Mapped[int] = mapped_column(ForeignKey("patients.id", ondelete="CASCADE"), nullable=False, index=True)
    appointment_id: Mapped[Optional[int]] = mapped_column(ForeignKey("appointments.id", ondelete="SET NULL"), nullable=True, index=True)
    template_id: Mapped[int] = mapped_column(ForeignKey("consent_templates.id", ondelete="RESTRICT"), nullable=False, index=True)

    template_version: Mapped[int] = mapped_column(Integer, nullable=False)
    content_snapshot: Mapped[str] = mapped_column(Text, nullable=False)

    status: Mapped[ConsentStatus] = mapped_column(
        Enum(ConsentStatus, name="consentstatus"),
        server_default=ConsentStatus.PENDING.value,
        nullable=False,
        index=True,
    )

    accepted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    declined_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    accepted_by_user_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    patient_name_snapshot: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    decision_metadata: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    # Relationships
    clinic: Mapped["Clinic"] = relationship("Clinic")
    patient: Mapped["Patient"] = relationship("Patient")
    appointment: Mapped[Optional["Appointment"]] = relationship("Appointment")
    template: Mapped["ConsentTemplate"] = relationship("ConsentTemplate")
    accepted_by_user: Mapped[Optional["User"]] = relationship("User")

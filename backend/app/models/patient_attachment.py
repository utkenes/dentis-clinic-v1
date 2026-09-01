import enum
from datetime import datetime
from typing import TYPE_CHECKING, Optional
from sqlalchemy import String, Text, DateTime, ForeignKey, Integer, Enum, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base

if TYPE_CHECKING:
    from app.models.clinic import Clinic
    from app.models.patient import Patient
    from app.models.user import User


class AttachmentCategory(str, enum.Enum):
    XRAY = "XRAY"
    PHOTO = "PHOTO"
    REPORT = "REPORT"
    CONSENT_FORM = "CONSENT_FORM"
    LAB_DOCUMENT = "LAB_DOCUMENT"
    OTHER = "OTHER"


class PatientAttachment(Base):
    """
    Patient file attachments with categories and storage abstraction metadata.
    """
    __tablename__ = "patient_attachments"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    clinic_id: Mapped[int] = mapped_column(ForeignKey("clinics.id", ondelete="CASCADE"), nullable=False, index=True)
    patient_id: Mapped[int] = mapped_column(ForeignKey("patients.id", ondelete="CASCADE"), nullable=False, index=True)
    uploaded_by_user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)

    category: Mapped[AttachmentCategory] = mapped_column(
        Enum(AttachmentCategory, name="attachmentcategory"),
        default=AttachmentCategory.OTHER,
        nullable=False,
        index=True,
    )
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    storage_key: Mapped[str] = mapped_column(String(500), nullable=False)
    mime_type: Mapped[str] = mapped_column(String(100), nullable=False)
    size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    # Relationships
    clinic: Mapped["Clinic"] = relationship("Clinic")
    patient: Mapped["Patient"] = relationship("Patient")
    uploaded_by_user: Mapped["User"] = relationship("User")

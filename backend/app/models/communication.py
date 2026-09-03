import enum
from datetime import datetime
from typing import Optional, List, TYPE_CHECKING
from sqlalchemy import String, Boolean, DateTime, Enum, Integer, ForeignKey, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base

if TYPE_CHECKING:
    from app.models.clinic import Clinic
    from app.models.user import User
    from app.models.patient import Patient


class CommunicationChannel(str, enum.Enum):
    IN_APP = "IN_APP"
    EMAIL = "EMAIL"
    SMS = "SMS"


class CommunicationMessageStatus(str, enum.Enum):
    QUEUED = "QUEUED"
    PROCESSING = "PROCESSING"
    SENT = "SENT"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"
    SKIPPED = "SKIPPED"


class AutomationEventType(str, enum.Enum):
    APPOINTMENT_REMINDER_24H = "APPOINTMENT_REMINDER_24H"
    APPOINTMENT_REMINDER_2H = "APPOINTMENT_REMINDER_2H"
    RECALL_REMINDER = "RECALL_REMINDER"
    POST_TREATMENT_FOLLOWUP = "POST_TREATMENT_FOLLOWUP"
    MANUAL_MESSAGE = "MANUAL_MESSAGE"


class CommunicationTemplate(Base):
    """
    İletişim Şablonu Modeli.
    Sistem varsayılan şablonları (`is_system=True`, `clinic_id=None`) ve kliniğe özel özelleştirilmiş şablonları saklar.
    """
    __tablename__ = "communication_templates"
    __table_args__ = (
        UniqueConstraint("clinic_id", "code", name="uq_comm_templates_clinic_code"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    clinic_id: Mapped[Optional[int]] = mapped_column(ForeignKey("clinics.id", ondelete="CASCADE"), nullable=True, index=True)
    code: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    channel: Mapped[str] = mapped_column(String(20), default=CommunicationChannel.EMAIL.value, nullable=False, index=True)
    event_type: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    subject: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    body: Mapped[str] = mapped_column(String(2000), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    is_system: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class CommunicationAutomationRule(Base):
    """
    İletişim Otomasyon Kuralı Modeli.
    Randevu öncesi hatırlatma, recall veya tedavi sonrası takip kurallarını saklar.
    """
    __tablename__ = "communication_automation_rules"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    clinic_id: Mapped[int] = mapped_column(ForeignKey("clinics.id", ondelete="CASCADE"), nullable=False, index=True)
    event_type: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    channel: Mapped[str] = mapped_column(String(20), default=CommunicationChannel.EMAIL.value, nullable=False)
    template_id: Mapped[int] = mapped_column(ForeignKey("communication_templates.id", ondelete="RESTRICT"), nullable=False)
    offset_minutes: Mapped[int] = mapped_column(Integer, default=1440, nullable=False)  # e.g. 1440 = 24h before
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class CommunicationMessage(Base):
    """
    İletişim Mesajı Kuyruğu ve Geçmişi Modeli.
    
    Idempotency & Worker Safety:
    1. `event_key` DB düzeyinde benzersizdir (`UniqueConstraint("clinic_id", "event_key")`).
    2. Worker `FOR UPDATE SKIP LOCKED` ile mesajları çeker.
    3. `processing_started_at` çöken worker durumunda bayat (stale) mesajları kurtarır.
    4. `quota_consumed` SMS kotasının tekrarlı denemelerde mükerrer düşmesini engeller.
    """
    __tablename__ = "communication_messages"
    __table_args__ = (
        UniqueConstraint("clinic_id", "event_key", name="uq_comm_messages_clinic_event_key"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    clinic_id: Mapped[int] = mapped_column(ForeignKey("clinics.id", ondelete="CASCADE"), nullable=False, index=True)
    patient_id: Mapped[int] = mapped_column(ForeignKey("patients.id", ondelete="CASCADE"), nullable=False, index=True)
    appointment_id: Mapped[Optional[int]] = mapped_column(ForeignKey("appointments.id", ondelete="SET NULL"), nullable=True, index=True)
    recall_id: Mapped[Optional[int]] = mapped_column(ForeignKey("recalls.id", ondelete="SET NULL"), nullable=True, index=True)
    instruction_id: Mapped[Optional[int]] = mapped_column(ForeignKey("patient_instructions.id", ondelete="SET NULL"), nullable=True, index=True)
    template_id: Mapped[Optional[int]] = mapped_column(ForeignKey("communication_templates.id", ondelete="SET NULL"), nullable=True)

    channel: Mapped[str] = mapped_column(String(20), default=CommunicationChannel.EMAIL.value, nullable=False, index=True)
    event_key: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, index=True)
    recipient_masked: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    subject: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    body_snapshot: Mapped[str] = mapped_column(String(2000), nullable=False)

    status: Mapped[str] = mapped_column(String(20), default=CommunicationMessageStatus.QUEUED.value, nullable=False, index=True)
    scheduled_for: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    sent_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    failed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    processing_started_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True, index=True)
    
    quota_consumed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    failure_reason: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    attempts = relationship("CommunicationAttempt", back_populates="message", cascade="all, delete-orphan")


class CommunicationAttempt(Base):
    """
    İletişim Gönderim Denemesi Modeli.
    Sağlayıcı düzeyindeki tekil gönderim denemelerini ve hata kodlarını kaydeder.
    """
    __tablename__ = "communication_attempts"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    message_id: Mapped[int] = mapped_column(ForeignKey("communication_messages.id", ondelete="CASCADE"), nullable=False, index=True)
    attempt_number: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    provider: Mapped[str] = mapped_column(String(50), nullable=False)
    
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False)
    
    provider_message_id: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    error_code: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    error_message_safe: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)

    message = relationship("CommunicationMessage", back_populates="attempts")

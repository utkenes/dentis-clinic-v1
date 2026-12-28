"""
Hasta Muayene Öncesi / Sonrası AI Klinik Triyaj Oturum Kayıtları Modeli.
"""

from datetime import datetime
from typing import TYPE_CHECKING, Optional

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.clinic import Clinic
    from app.models.patient import Patient
    from app.models.user import User


class AiTriageLog(Base):
    """
    Hastanın muayene öncesi (PRE_VISIT) veya muayene sonrası (POST_VISIT)
    AI Klinik Asistan üzerinden yaptığı triyaj değerlendirmelerini hekim ekranına
    düşürmek üzere kalıcı olarak saklar.
    """

    __tablename__ = "ai_triage_logs"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    clinic_id: Mapped[int] = mapped_column(
        ForeignKey("clinics.id", ondelete="CASCADE"), nullable=False, index=True
    )
    patient_id: Mapped[int] = mapped_column(
        ForeignKey("patients.id", ondelete="CASCADE"), nullable=False, index=True
    )
    created_by_user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )

    mode: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    patient_message: Mapped[str] = mapped_column(Text, nullable=False)
    pain_scale: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    urgency_score: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    triage_level: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    triage_badge_tr: Mapped[str] = mapped_column(String(120), nullable=False)
    recommended_department: Mapped[str] = mapped_column(String(160), nullable=False)
    assistant_reply_tr: Mapped[str] = mapped_column(Text, nullable=False)
    red_flags_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    probable_conditions_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    attached_caries_count: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    is_reviewed_by_doctor: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False, index=True
    )
    reviewed_by_user_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    reviewed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    clinic: Mapped["Clinic"] = relationship("Clinic")
    patient: Mapped["Patient"] = relationship("Patient")
    created_by_user: Mapped["User"] = relationship("User", foreign_keys=[created_by_user_id])
    reviewed_by_user: Mapped[Optional["User"]] = relationship(
        "User", foreign_keys=[reviewed_by_user_id]
    )


class AiRadiologyScan(Base):
    """
    Hasta dosyası veya hasta ön-muayene ekranı üzerinden yapılan AI röntgen / ağız içi
    fotoğraf çürük analizlerinin kalıcı radyoloji arşivi ve boylamsal ilerleme kaydı.
    """

    __tablename__ = "ai_radiology_scans"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    clinic_id: Mapped[int] = mapped_column(
        ForeignKey("clinics.id", ondelete="CASCADE"), nullable=False, index=True
    )
    patient_id: Mapped[int] = mapped_column(
        ForeignKey("patients.id", ondelete="CASCADE"), nullable=False, index=True
    )
    created_by_user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )

    analysis_id: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    source_label: Mapped[str] = mapped_column(String(180), nullable=False)
    modality: Mapped[str] = mapped_column(String(40), nullable=False)
    pipeline_version: Mapped[str] = mapped_column(String(80), nullable=False)
    segmented_crown_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    lesion_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    caries_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    max_icdas_score: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    max_pulp_proximity: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    overall_risk_level: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    summary_tr: Mapped[str] = mapped_column(Text, nullable=False)
    detected_teeth_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    clinic: Mapped["Clinic"] = relationship("Clinic")
    patient: Mapped["Patient"] = relationship("Patient")
    created_by_user: Mapped["User"] = relationship("User")

"""
Yönetim Dashboard Özet Metrikleri Uç Noktası.

Bu modül /admin/dashboard uç noktasını yönetir (Personel ve Admin erişebilir).
"""

from typing import Any
from datetime import datetime, timezone
from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.db.session import veritabani_oturumu_al
from app.api.deps import mevcut_personel_getir, get_user_clinic_id

from app.models.user import User
from app.models.appointment import Appointment, AppointmentStatus
from app.models.doctor import Doctor
from app.models.service import Service
from app.schemas.dashboard import DashboardSummaryResponse
from app.services import appointment_service

router = APIRouter()


@router.get("", response_model=DashboardSummaryResponse)
def dashboard_ozetini_getir(
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_personel: User = Depends(mevcut_personel_getir),
) -> Any:
    """
    Kliniğe ait dashboard performans metriklerini sunucu tarafı SQL aggregate sorguları ile döndürür.
    Multi-tenant izolasyonu: Sadece kullanıcının bağlı olduğu klinik verilerini hesaplar.
    """
    klinik_id = get_user_clinic_id(mevcut_personel, db)

    simdiki_zaman = datetime.now(timezone.utc)
    today_date = simdiki_zaman.date()

    # 1. Bugünün randevu sayısı
    today_count = (
        db.query(func.count(Appointment.id))
        .filter(
            Appointment.clinic_id == klinik_id,
            func.date(Appointment.start_datetime) == today_date,
        )
        .scalar()
        or 0
    )

    # 2. Gelecek (Onaylı veya Beklemede) randevu sayısı
    upcoming_count = (
        db.query(func.count(Appointment.id))
        .filter(
            Appointment.clinic_id == klinik_id,
            Appointment.start_datetime >= simdiki_zaman,
            Appointment.status.in_([AppointmentStatus.PENDING, AppointmentStatus.CONFIRMED]),
        )
        .scalar()
        or 0
    )

    # 3. Aktif doktor sayısı
    active_doctors = (
        db.query(func.count(Doctor.id))
        .filter(Doctor.clinic_id == klinik_id, Doctor.is_active == True)
        .scalar()
        or 0
    )

    # 4. Aktif hizmet sayısı
    active_services = (
        db.query(func.count(Service.id))
        .filter(Service.clinic_id == klinik_id, Service.is_active == True)
        .scalar()
        or 0
    )

    # 5. Bugünün randevu akışı
    today_feed = appointment_service.klinik_randevularini_getir(
        db=db,
        klinik_id=klinik_id,
        tarih=today_date.strftime("%Y-%m-%d"),
    )

    return DashboardSummaryResponse(
        today_appointments_count=today_count,
        upcoming_appointments_count=upcoming_count,
        active_doctors_count=active_doctors,
        active_services_count=active_services,
        today_feed=today_feed,
    )

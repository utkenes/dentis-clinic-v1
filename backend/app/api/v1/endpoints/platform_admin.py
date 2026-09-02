"""
Platform Admin Endpoints for SaaS Aggregate Analytics and Tenant Management.
"""

from typing import Any
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import veritabani_oturumu_al
from app.api.deps import mevcut_platform_admin_getir
from app.models.user import User
from app.models.clinic import Clinic, SubscriptionStatus
from app.schemas.saas import (
    PlatformMetricsResponse,
    PlatformClinicsListResponse,
    PlatformStatusUpdateRequest,
)
from app.services import platform_metrics_service

router = APIRouter()


@router.get("/metrics", response_model=PlatformMetricsResponse)
def platform_metriklerini_getir(
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_platform_admin: User = Depends(mevcut_platform_admin_getir),
) -> Any:
    """
    Platform Admin için SaaS toplam metriklerini getirir (Hasta özel klinik verilerine erişilmez).
    """
    return platform_metrics_service.get_platform_metrics(db=db)


@router.get("/clinics", response_model=PlatformClinicsListResponse)
def tum_klinikleri_listele(
    page: int = 1,
    page_size: int = 50,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_platform_admin: User = Depends(mevcut_platform_admin_getir),
) -> Any:
    """
    Platform Admin için tüm klinik kiracılarını abonelik durumu ve kullanıcı sayılarıyla listeler.
    """
    return platform_metrics_service.list_platform_clinics(db=db, page=page, page_size=page_size)


@router.post("/clinics/{clinic_id}/status")
def klinik_durumunu_guncelle(
    clinic_id: int,
    payload: PlatformStatusUpdateRequest,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_platform_admin: User = Depends(mevcut_platform_admin_getir),
) -> Any:
    """
    Platform Admin bir kliniği askıya alabilir (SUSPENDED) veya yeniden aktifleştirebilir (ACTIVE).
    """
    clinic = db.query(Clinic).filter(Clinic.id == clinic_id).first()
    if not clinic:
        raise HTTPException(status_code=404, detail="Klinik bulunamadı.")

    if payload.new_status not in (SubscriptionStatus.ACTIVE.value, SubscriptionStatus.SUSPENDED.value):
        raise HTTPException(status_code=400, detail="Geçersiz durum (ACTIVE veya SUSPENDED olmalıdır).")

    clinic.subscription_status = payload.new_status
    if payload.new_status == SubscriptionStatus.SUSPENDED.value:
        from datetime import datetime, timezone
        clinic.suspended_at = datetime.now(timezone.utc)

    db.commit()
    return {
        "clinic_id": clinic.id,
        "subscription_status": clinic.subscription_status,
        "message": f"Klinik durumu '{payload.new_status}' olarak güncellendi.",
    }

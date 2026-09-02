"""
Admin & Owner Subscription & Plan Management Endpoints.
"""

from typing import Any, List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import veritabani_oturumu_al
from app.api.deps import mevcut_personel_getir, mevcut_owner_getir
from app.models.user import User
from app.models.clinic import Clinic
from app.models.saas import SubscriptionPlan
from app.schemas.saas import (
    EntitlementsOverviewResponse,
    SubscriptionPlanResponse,
    ChangePlanRequest,
    CancelSubscriptionRequest,
)
from app.services import entitlement_service
from app.services import billing_provider_service

router = APIRouter()


@router.get("/entitlements", response_model=EntitlementsOverviewResponse)
def abonelik_ve_yetki_ozetini_getir(
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_personel: User = Depends(mevcut_personel_getir),
) -> Any:
    """
    Oturum açmış kliniğin güncel abonelik paketini, tüm özellik yetkilerini ve zaman pencereli kullanım kotalarını getirir.
    """
    return entitlement_service.get_clinic_entitlement_overview(db=db, clinic_id=mevcut_personel.clinic_id)


@router.get("/plans", response_model=List[SubscriptionPlanResponse])
def tum_planlari_listele(
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_personel: User = Depends(mevcut_personel_getir),
) -> Any:
    """
    Sistemdeki mevcut tüm aktif abonelik planlarını karşılaştırma için getirir.
    """
    entitlement_service.seed_subscription_plans_if_needed(db)
    return db.query(SubscriptionPlan).filter(SubscriptionPlan.is_active == True).all()


@router.post("/change-plan")
def plan_degistir(
    payload: ChangePlanRequest,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_owner: User = Depends(mevcut_owner_getir),
) -> Any:
    """
    Klinik abonelik planını yükseltir veya düşürür (Sadece Klinik Sahibi / Owner).
    Plan düşürme sırasında mevcut kullanım hedef limiti aşıyorsa DOWNGRADE_LIMIT_CONFLICT (409) hatası verir.
    """
    clinic = db.query(Clinic).filter(Clinic.id == mevcut_owner.clinic_id).first()
    provider = billing_provider_service.get_billing_provider()
    sub = provider.change_plan(
        db=db,
        clinic=clinic,
        target_plan_code=payload.target_plan_code,
        billing_cycle=payload.billing_cycle,
    )
    return entitlement_service.get_clinic_entitlement_overview(db=db, clinic_id=clinic.id)


@router.post("/cancel")
def aboneligi_iptal_et(
    payload: CancelSubscriptionRequest,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_owner: User = Depends(mevcut_owner_getir),
) -> Any:
    """
    Klinik aboneliğini iptal eder (Sadece Klinik Sahibi / Owner).
    90 günlük veri saklama (retention) süresi başlatılır.
    """
    clinic = db.query(Clinic).filter(Clinic.id == mevcut_owner.clinic_id).first()
    provider = billing_provider_service.get_billing_provider()
    provider.cancel_subscription(db=db, clinic=clinic, reason=payload.cancellation_reason)
    return {
        "message": "Aboneliğiniz başarıyla iptal edildi. 90 günlük saklama süresi başlatıldı.",
        "subscription_status": clinic.subscription_status,
        "retention_expires_at": clinic.retention_expires_at.isoformat() if clinic.retention_expires_at else None,
    }

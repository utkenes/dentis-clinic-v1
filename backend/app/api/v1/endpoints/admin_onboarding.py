"""
Admin Onboarding Wizard Endpoints.
"""

from typing import Any
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import veritabani_oturumu_al
from app.api.deps import mevcut_personel_getir, mevcut_admin_getir
from app.models.user import User
from app.schemas.saas import OnboardingStatusResponse, OnboardingStepUpdateRequest
from app.services import onboarding_service

router = APIRouter()


@router.get("/status", response_model=OnboardingStatusResponse)
def onboarding_durumunu_getir(
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_personel: User = Depends(mevcut_personel_getir),
) -> Any:
    """
    Kliniğin mevcut onboarding durumunu ve son tamamlanan adımı getirir.
    """
    return onboarding_service.get_onboarding_status(db=db, clinic_id=mevcut_personel.clinic_id)


@router.post("/step/{step_number}", response_model=OnboardingStatusResponse)
def onboarding_adimini_guncelle(
    step_number: int,
    payload: OnboardingStepUpdateRequest,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_admin: User = Depends(mevcut_admin_getir),
) -> Any:
    """
    Onboarding ilerlemesini belirtilen adıma (1-8) günceller.
    """
    return onboarding_service.update_onboarding_step(
        db=db,
        clinic_id=mevcut_admin.clinic_id,
        step_number=step_number,
        step_data=payload.step_data,
    )


@router.post("/complete", response_model=OnboardingStatusResponse)
def onboarding_tamamla(
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_admin: User = Depends(mevcut_admin_getir),
) -> Any:
    """
    Onboarding sürecini tamamlandı (COMPLETED) olarak işaretler (Idempotent).
    """
    return onboarding_service.complete_onboarding(db=db, clinic_id=mevcut_admin.clinic_id)

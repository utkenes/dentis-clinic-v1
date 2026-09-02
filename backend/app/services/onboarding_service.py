"""
Onboarding Service: Step-by-step clinic onboarding progress persistence and idempotent completion.
Steps:
1. Clinic Information
2. Working Hours
3. Services Setup
4. First Doctor Profile
5. Staff Invitation (Optional)
6. Branding / Logo (Optional)
7. Notification Preferences
8. Summary & Finish
"""

from datetime import datetime, timezone
from typing import Dict, Any, Optional
from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.clinic import Clinic, OnboardingStatus


def get_onboarding_status(db: Session, clinic_id: int) -> Dict[str, Any]:
    clinic = db.query(Clinic).filter(Clinic.id == clinic_id).first()
    if not clinic:
        raise HTTPException(status_code=404, detail="Klinik bulunamadı.")

    return {
        "clinic_id": clinic.id,
        "onboarding_status": clinic.onboarding_status,
        "onboarding_step": clinic.onboarding_step,
        "onboarding_completed_at": clinic.onboarding_completed_at.isoformat() if clinic.onboarding_completed_at else None,
        "is_completed": clinic.onboarding_status == OnboardingStatus.COMPLETED.value,
    }


def update_onboarding_step(db: Session, clinic_id: int, step_number: int, step_data: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    clinic = db.query(Clinic).filter(Clinic.id == clinic_id).first()
    if not clinic:
        raise HTTPException(status_code=404, detail="Klinik bulunamadı.")

    if step_number < 1 or step_number > 8:
        raise HTTPException(status_code=400, detail="Geçersiz adım numarası (1-8 arası olmalıdır).")

    clinic.onboarding_status = OnboardingStatus.IN_PROGRESS.value
    clinic.onboarding_step = max(clinic.onboarding_step, step_number)

    # Optional step-data updates (e.g. logo, branding color)
    if step_data:
        if "primary_color" in step_data:
            clinic.primary_color = step_data["primary_color"]
        if "logo_url" in step_data:
            clinic.logo_url = step_data["logo_url"]
        if "phone" in step_data:
            clinic.phone = step_data["phone"]
        if "address" in step_data:
            clinic.address = step_data["address"]

    db.commit()
    db.refresh(clinic)
    return get_onboarding_status(db, clinic_id)


def complete_onboarding(db: Session, clinic_id: int) -> Dict[str, Any]:
    """
    Idempotently marks clinic onboarding as COMPLETED.
    """
    clinic = db.query(Clinic).filter(Clinic.id == clinic_id).first()
    if not clinic:
        raise HTTPException(status_code=404, detail="Klinik bulunamadı.")

    if clinic.onboarding_status != OnboardingStatus.COMPLETED.value:
        clinic.onboarding_status = OnboardingStatus.COMPLETED.value
        clinic.onboarding_step = 8
        clinic.onboarding_completed_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(clinic)

    return get_onboarding_status(db, clinic_id)

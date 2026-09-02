"""
Entitlement & Quota Service: Central service for checking plan feature entitlements and time-window aware usage limits.
"""

from datetime import datetime, timezone
from typing import Dict, Any, List
from fastapi import HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.models.clinic import Clinic
from app.models.saas import (
    SubscriptionPlan,
    PlanFeature,
    PlanLimit,
    ClinicSubscription,
    PlanCode,
)
from app.models.doctor import Doctor
from app.models.user import User, UserRole
from app.models.patient import Patient
from app.models.appointment import Appointment
from app.models.patient_attachment import PatientAttachment


DEFAULT_PLANS = {
    PlanCode.FREE_TRIAL.value: {
        "name": "Ücretsiz Deneme",
        "description": "14 Günlük Tam Özellikli Deneme Paketi",
        "monthly_price": 0.0,
        "features": {
            "patient_management": True,
            "appointment_management": True,
            "clinical_notes": True,
            "prescriptions": True,
            "lab_management": False,
            "recalls": True,
            "clinical_tasks": True,
            "attachments": True,
            "consent_management": True,
            "data_exports": True,
            "advanced_audit": False,
            "advanced_search": True,
            "custom_branding": False,
            "sms_notifications": False,
            "multi_doctor": True,
            "analytics": False,
        },
        "limits": {
            "max_doctors": 2,
            "max_staff": 3,
            "max_patients": 50,
            "max_monthly_appointments": 100,
            "max_storage_mb": 500,
            "max_monthly_sms": 0,
            "max_attachment_size_mb": 20,
        },
    },
    PlanCode.STARTER.value: {
        "name": "Başlangıç Paketi",
        "description": "Küçük Klinikler İçin Temel İhtiyaçlar",
        "monthly_price": 999.0,
        "features": {
            "patient_management": True,
            "appointment_management": True,
            "clinical_notes": True,
            "prescriptions": True,
            "lab_management": False,
            "recalls": True,
            "clinical_tasks": True,
            "attachments": True,
            "consent_management": False,
            "data_exports": True,
            "advanced_audit": False,
            "advanced_search": True,
            "custom_branding": False,
            "sms_notifications": False,
            "multi_doctor": True,
            "analytics": False,
        },
        "limits": {
            "max_doctors": 3,
            "max_staff": 5,
            "max_patients": 500,
            "max_monthly_appointments": 300,
            "max_storage_mb": 2000,
            "max_monthly_sms": 100,
            "max_attachment_size_mb": 20,
        },
    },
    PlanCode.PROFESSIONAL.value: {
        "name": "Profesyonel Paket",
        "description": "Büyüyen Klinikler İçin Tüm Klinik ve Laboratuvar Modülleri",
        "monthly_price": 2499.0,
        "features": {
            "patient_management": True,
            "appointment_management": True,
            "clinical_notes": True,
            "prescriptions": True,
            "lab_management": True,
            "recalls": True,
            "clinical_tasks": True,
            "attachments": True,
            "consent_management": True,
            "data_exports": True,
            "advanced_audit": True,
            "advanced_search": True,
            "custom_branding": True,
            "sms_notifications": True,
            "multi_doctor": True,
            "analytics": True,
        },
        "limits": {
            "max_doctors": 10,
            "max_staff": 20,
            "max_patients": 5000,
            "max_monthly_appointments": 2000,
            "max_storage_mb": 10000,
            "max_monthly_sms": 1000,
            "max_attachment_size_mb": 50,
        },
    },
    PlanCode.ENTERPRISE.value: {
        "name": "Kurumsal Paket",
        "description": "Sınırsız Kapasite ve Özel Destek",
        "monthly_price": 5999.0,
        "features": {
            "patient_management": True,
            "appointment_management": True,
            "clinical_notes": True,
            "prescriptions": True,
            "lab_management": True,
            "recalls": True,
            "clinical_tasks": True,
            "attachments": True,
            "consent_management": True,
            "data_exports": True,
            "advanced_audit": True,
            "advanced_search": True,
            "custom_branding": True,
            "sms_notifications": True,
            "multi_doctor": True,
            "analytics": True,
        },
        "limits": {
            "max_doctors": -1,
            "max_staff": -1,
            "max_patients": -1,
            "max_monthly_appointments": -1,
            "max_storage_mb": -1,
            "max_monthly_sms": -1,
            "max_attachment_size_mb": 100,
        },
    },
}


def seed_subscription_plans_if_needed(db: Session) -> None:
    """
    Seeds default subscription plans, features, and limits if database is missing them.
    """
    existing_count = db.query(SubscriptionPlan).count()
    if existing_count > 0:
        return

    for code, data in DEFAULT_PLANS.items():
        plan = SubscriptionPlan(
            code=code,
            name=data["name"],
            description=data["description"],
            monthly_price=data["monthly_price"],
            currency="TRY",
            is_active=True,
        )
        db.add(plan)
        db.flush()

        for f_key, f_val in data["features"].items():
            db.add(PlanFeature(plan_id=plan.id, feature_key=f_key, is_enabled=f_val))

        for l_key, l_val in data["limits"].items():
            db.add(PlanLimit(plan_id=plan.id, limit_key=l_key, limit_value=l_val))

    db.commit()


def get_clinic_subscription(db: Session, clinic_id: int) -> ClinicSubscription:
    """
    Gets or creates a default FREE_TRIAL subscription for a clinic.
    """
    seed_subscription_plans_if_needed(db)

    sub = db.query(ClinicSubscription).filter(ClinicSubscription.clinic_id == clinic_id).first()
    if not sub:
        trial_plan = db.query(SubscriptionPlan).filter(SubscriptionPlan.code == PlanCode.FREE_TRIAL.value).first()
        now = datetime.now(timezone.utc)
        period_end = now.replace(day=now.day + 14 if now.day <= 14 else 28) # ~14 days

        sub = ClinicSubscription(
            clinic_id=clinic_id,
            plan_id=trial_plan.id,
            status="TRIAL",
            started_at=now,
            current_period_start=now,
            current_period_end=period_end,
            trial_ends_at=period_end,
        )
        db.add(sub)
        db.commit()
        db.refresh(sub)
    return sub


def check_feature_entitlement(db: Session, clinic_id: int, feature_key: str) -> bool:
    """
    Checks if a feature is enabled for the clinic's current plan.
    """
    sub = get_clinic_subscription(db, clinic_id)
    feature = (
        db.query(PlanFeature)
        .filter(PlanFeature.plan_id == sub.plan_id, PlanFeature.feature_key == feature_key)
        .first()
    )

    if not feature or not feature.is_enabled:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "code": "FEATURE_NOT_AVAILABLE",
                "message": f"'{feature_key}' özelliği mevcut abonelik paketinizde tanımlı değildir.",
                "details": {"feature_key": feature_key, "plan_id": sub.plan_id},
                "detail": f"'{feature_key}' özelliği mevcut abonelik paketinizde tanımlı değildir.",
            },
        )
    return True


def check_usage_limit(db: Session, clinic_id: int, limit_key: str, increment: int = 1) -> Dict[str, Any]:
    """
    Performs source-of-truth count checks against plan limits.
    Periodic limits (max_monthly_appointments, max_monthly_sms) query time-bounded window [current_period_start, current_period_end).
    """
    sub = get_clinic_subscription(db, clinic_id)
    limit = (
        db.query(PlanLimit)
        .filter(PlanLimit.plan_id == sub.plan_id, PlanLimit.limit_key == limit_key)
        .first()
    )

    limit_value = limit.limit_value if limit else -1
    if limit_value == -1:
        # Unlimited
        return {"limit_key": limit_key, "limit_value": -1, "current_value": 0, "is_allowed": True}

    current_value = 0

    if limit_key == "max_doctors":
        current_value = db.query(Doctor).filter(Doctor.clinic_id == clinic_id, Doctor.is_active == True).count()

    elif limit_key == "max_staff":
        current_value = (
            db.query(User)
            .filter(
                User.clinic_id == clinic_id,
                User.role.in_([UserRole.STAFF.value, UserRole.ADMIN.value, UserRole.CLINIC_OWNER.value]),
                User.is_active == True,
            )
            .count()
        )

    elif limit_key == "max_patients":
        current_value = db.query(Patient).filter(Patient.clinic_id == clinic_id, Patient.is_archived == False).count()

    elif limit_key == "max_monthly_appointments":
        # Time-window aware query bounded by current billing cycle
        current_value = (
            db.query(Appointment)
            .filter(
                Appointment.clinic_id == clinic_id,
                Appointment.created_at >= sub.current_period_start,
                Appointment.created_at < sub.current_period_end,
            )
            .count()
        )

    elif limit_key == "max_storage_mb":
        total_bytes = (
            db.query(func.coalesce(func.sum(PatientAttachment.size_bytes), 0))
            .filter(PatientAttachment.clinic_id == clinic_id)
            .scalar()
        )
        current_value = int(total_bytes / (1024 * 1024))

    if current_value + increment > limit_value:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "code": "PLAN_LIMIT_EXCEEDED",
                "message": f"'{limit_key}' paketinize ait kullanım limiti aşıldı ({current_value}/{limit_value}).",
                "details": {
                    "limit_key": limit_key,
                    "limit_value": limit_value,
                    "current_value": current_value,
                },
                "detail": f"'{limit_key}' paketinize ait kullanım limiti aşıldı ({current_value}/{limit_value}).",
            },
        )

    return {
        "limit_key": limit_key,
        "limit_value": limit_value,
        "current_value": current_value,
        "is_allowed": True,
    }


def get_clinic_entitlement_overview(db: Session, clinic_id: int) -> Dict[str, Any]:
    """
    Returns full features dictionary and current usage quotas overview for UI rendering.
    """
    sub = get_clinic_subscription(db, clinic_id)
    plan = db.query(SubscriptionPlan).filter(SubscriptionPlan.id == sub.plan_id).first()

    features_dict = {f.feature_key: f.is_enabled for f in plan.features}
    limits_dict = {}

    for lim in plan.limits:
        key = lim.limit_key
        val = lim.limit_value
        if val == -1:
            limits_dict[key] = {"limit_value": -1, "current_value": 0, "usage_percentage": 0}
        else:
            res = check_usage_limit(db, clinic_id, key, increment=0)
            curr = res["current_value"]
            pct = min(100, int((curr / val) * 100)) if val > 0 else 0
            limits_dict[key] = {"limit_value": val, "current_value": curr, "usage_percentage": pct}

    return {
        "subscription_id": sub.id,
        "clinic_id": clinic_id,
        "plan_code": plan.code,
        "plan_name": plan.name,
        "status": sub.status,
        "billing_cycle": sub.billing_cycle,
        "current_period_start": sub.current_period_start.isoformat(),
        "current_period_end": sub.current_period_end.isoformat(),
        "features": features_dict,
        "quotas": limits_dict,
    }

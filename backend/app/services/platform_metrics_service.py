"""
Platform Metrics Service: SaaS aggregate analytics and tenant lifecycle management for Platform Admins.
"""

from typing import Dict, Any, List
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.models.clinic import Clinic, SubscriptionStatus
from app.models.saas import ClinicSubscription, SubscriptionPlan
from app.models.user import User
from app.models.appointment import Appointment


def get_platform_metrics(db: Session) -> Dict[str, Any]:
    """
    Returns aggregate SaaS platform metrics for PLATFORM_ADMIN.
    Does NOT access or expose patient-level clinical records.
    """
    total_clinics = db.query(Clinic).count()
    trial_clinics = db.query(Clinic).filter(Clinic.subscription_status == SubscriptionStatus.TRIAL.value).count()
    active_clinics = db.query(Clinic).filter(Clinic.subscription_status == SubscriptionStatus.ACTIVE.value).count()
    suspended_clinics = db.query(Clinic).filter(Clinic.subscription_status == SubscriptionStatus.SUSPENDED.value).count()
    cancelled_clinics = db.query(Clinic).filter(Clinic.subscription_status == SubscriptionStatus.CANCELLED.value).count()

    total_active_users = db.query(User).filter(User.is_active == True).count()
    total_appointments = db.query(Appointment).count()

    # Plan distribution
    plan_counts = (
        db.query(SubscriptionPlan.code, func.count(ClinicSubscription.id))
        .join(ClinicSubscription, SubscriptionPlan.id == ClinicSubscription.plan_id)
        .group_by(SubscriptionPlan.code)
        .all()
    )
    plan_distribution = {code: count for code, count in plan_counts}

    return {
        "total_clinics": total_clinics,
        "trial_clinics": trial_clinics,
        "active_clinics": active_clinics,
        "suspended_clinics": suspended_clinics,
        "cancelled_clinics": cancelled_clinics,
        "total_active_users": total_active_users,
        "total_appointments": total_appointments,
        "plan_distribution": plan_distribution,
    }


def list_platform_clinics(db: Session, page: int = 1, page_size: int = 50) -> Dict[str, Any]:
    """
    Lists all clinic tenants with high-level subscription status and user counts.
    """
    query = db.query(Clinic).order_by(Clinic.created_at.desc())
    total = query.count()
    clinics = query.offset((page - 1) * page_size).limit(page_size).all()

    items = []
    for c in clinics:
        user_count = db.query(User).filter(User.clinic_id == c.id).count()
        sub = db.query(ClinicSubscription).filter(ClinicSubscription.clinic_id == c.id).first()
        plan_code = sub.plan.code if sub and sub.plan else "N/A"

        items.append({
            "id": c.id,
            "name": c.name,
            "slug": c.slug,
            "email": c.email,
            "phone": c.phone,
            "subscription_status": c.subscription_status,
            "plan_code": plan_code,
            "user_count": user_count,
            "onboarding_status": c.onboarding_status,
            "created_at": c.created_at.isoformat(),
        })

    return {
        "items": items,
        "total": total,
        "page": page,
        "page_size": page_size,
    }

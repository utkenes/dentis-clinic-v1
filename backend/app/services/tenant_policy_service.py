"""
Tenant Policy Service: Central policy engine for checking clinic lifecycle state.

Rules:
- TRIAL / ACTIVE: Full access according to RBAC.
- PAST_DUE: Grace period active. Normal clinical operations and mutations continue uninterrupted.
  Payment warning is logged/flagged, and plan expansions/upgrades are restricted.
- SUSPENDED: Read-only for existing medical data, login, billing reactivation, and export.
  All data mutations (POST, PUT, PATCH, DELETE) are blocked with TENANT_SUSPENDED (403).
- CANCELLED: All data mutations blocked with TENANT_CANCELLED (403). 90-day retention window is enforced.
"""

from datetime import datetime, timezone
from fastapi import HTTPException, status
from sqlalchemy.orm import Session
from app.models.clinic import Clinic, SubscriptionStatus


def check_tenant_mutation_access(clinic: Clinic, request_method: str = "POST") -> None:
    """
    Checks if the clinic lifecycle permits mutation requests (POST, PUT, PATCH, DELETE).
    Raises HTTPException 403 if SUSPENDED or CANCELLED.
    """
    if request_method.upper() not in ("POST", "PUT", "PATCH", "DELETE"):
        return

    sub_status = clinic.subscription_status

    if sub_status == SubscriptionStatus.SUSPENDED.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "code": "TENANT_SUSPENDED",
                "message": "Klinik hesabı askıya alınmıştır (SUSPENDED). Yeni işlem yapamazsınız.",
                "details": {
                    "subscription_status": sub_status,
                    "suspended_at": clinic.suspended_at.isoformat() if clinic.suspended_at else None,
                },
                "detail": "Klinik hesabı askıya alınmıştır (SUSPENDED). Yeni işlem yapamazsınız.",
            },
        )

    if sub_status == SubscriptionStatus.CANCELLED.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "code": "TENANT_CANCELLED",
                "message": "Klinik aboneliği sonlandırılmıştır (CANCELLED). Yalnızca veri aktarımı mümkündür.",
                "details": {
                    "subscription_status": sub_status,
                    "cancelled_at": clinic.cancelled_at.isoformat() if clinic.cancelled_at else None,
                    "retention_expires_at": clinic.retention_expires_at.isoformat() if clinic.retention_expires_at else None,
                },
                "detail": "Klinik aboneliği sonlandırılmıştır (CANCELLED). Yalnızca veri aktarımı mümkündür.",
            },
        )


def is_plan_expansion_allowed(clinic: Clinic) -> bool:
    """
    PAST_DUE, SUSPENDED, and CANCELLED status block plan expansions / add-on purchases.
    """
    return clinic.subscription_status in (SubscriptionStatus.TRIAL.value, SubscriptionStatus.ACTIVE.value)

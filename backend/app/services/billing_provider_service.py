"""
Billing Provider Abstraction: Pluggable interface for payment providers (Mock, Stripe, Iyzico).
Handles plan upgrade/downgrade validation and subscription lifecycle events.
"""

from abc import ABC, abstractmethod
from datetime import datetime, timezone, timedelta
from typing import Dict, Any, Optional
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.clinic import Clinic, SubscriptionStatus
from app.models.saas import (
    SubscriptionPlan,
    ClinicSubscription,
    BillingCustomer,
    BillingSubscription,
    PlanCode,
    PlanLimit,
)
from app.services.entitlement_service import check_usage_limit


class BillingProvider(ABC):
    @abstractmethod
    def create_customer(self, db: Session, clinic: Clinic) -> BillingCustomer:
        pass

    @abstractmethod
    def create_subscription(self, db: Session, clinic: Clinic, plan_code: str, billing_cycle: str) -> BillingSubscription:
        pass

    @abstractmethod
    def cancel_subscription(self, db: Session, clinic: Clinic, reason: Optional[str] = None) -> ClinicSubscription:
        pass

    @abstractmethod
    def change_plan(self, db: Session, clinic: Clinic, target_plan_code: str, billing_cycle: str) -> ClinicSubscription:
        pass

    @abstractmethod
    def verify_webhook_signature(self, payload: bytes, signature_header: str, secret: str) -> bool:
        pass


class MockBillingProvider(BillingProvider):
    def create_customer(self, db: Session, clinic: Clinic) -> BillingCustomer:
        customer = (
            db.query(BillingCustomer)
            .filter(BillingCustomer.clinic_id == clinic.id, BillingCustomer.provider == "MOCK")
            .first()
        )
        if not customer:
            customer = BillingCustomer(
                clinic_id=clinic.id,
                provider="MOCK",
                provider_customer_id=f"cus_mock_{clinic.id}_{int(datetime.now(timezone.utc).timestamp())}",
            )
            db.add(customer)
            db.commit()
            db.refresh(customer)
        return customer

    def create_subscription(self, db: Session, clinic: Clinic, plan_code: str, billing_cycle: str) -> BillingSubscription:
        plan = db.query(SubscriptionPlan).filter(SubscriptionPlan.code == plan_code).first()
        if not plan:
            raise HTTPException(status_code=404, detail="Plan bulunamadı.")

        customer = self.create_customer(db, clinic)
        now = datetime.now(timezone.utc)
        period_end = now + timedelta(days=365 if billing_cycle == "YEARLY" else 30)

        b_sub = BillingSubscription(
            clinic_id=clinic.id,
            provider="MOCK",
            provider_subscription_id=f"sub_mock_{clinic.id}_{int(now.timestamp())}",
            status="ACTIVE",
            current_period_start=now,
            current_period_end=period_end,
            metadata_json='{"is_simulated": true, "note": "SIMULATED BILLING (MOCK PROVIDER)"}',
        )
        db.add(b_sub)

        # Update ClinicSubscription
        c_sub = db.query(ClinicSubscription).filter(ClinicSubscription.clinic_id == clinic.id).first()
        if c_sub:
            c_sub.plan_id = plan.id
            c_sub.status = "ACTIVE"
            c_sub.billing_cycle = billing_cycle
            c_sub.current_period_start = now
            c_sub.current_period_end = period_end

        clinic.subscription_status = SubscriptionStatus.ACTIVE.value
        clinic.activated_at = now
        db.commit()
        return b_sub

    def change_plan(self, db: Session, clinic: Clinic, target_plan_code: str, billing_cycle: str) -> ClinicSubscription:
        target_plan = db.query(SubscriptionPlan).filter(SubscriptionPlan.code == target_plan_code).first()
        if not target_plan:
            raise HTTPException(status_code=404, detail="Hedef plan bulunamadı.")

        current_sub = db.query(ClinicSubscription).filter(ClinicSubscription.clinic_id == clinic.id).first()
        current_plan = db.query(SubscriptionPlan).filter(SubscriptionPlan.id == current_sub.plan_id).first() if current_sub else None

        # Validate Downgrade Conflict: check if current clinic usage exceeds target plan limits
        target_limits = db.query(PlanLimit).filter(PlanLimit.plan_id == target_plan.id).all()
        for lim in target_limits:
            limit_key = lim.limit_key
            target_limit_val = lim.limit_value
            if target_limit_val != -1:
                # Check current clinic usage
                try:
                    usage_res = check_usage_limit(db, clinic.id, limit_key, increment=0)
                    current_usage = usage_res["current_value"]
                    if current_usage > target_limit_val:
                        raise HTTPException(
                            status_code=status.HTTP_409_CONFLICT,
                            detail={
                                "code": "DOWNGRADE_LIMIT_CONFLICT",
                                "message": f"Plan düşürme engellendi: Mevcut '{limit_key}' kullanımınız ({current_usage}), hedef plan limitini ({target_limit_val}) aşıyor.",
                                "details": {
                                    "resource": limit_key,
                                    "current_usage": current_usage,
                                    "target_limit": target_limit_val,
                                },
                                "detail": f"Plan düşürme engellendi: Mevcut '{limit_key}' kullanımınız ({current_usage}), hedef plan limitini ({target_limit_val}) aşıyor.",
                            },
                        )
                except HTTPException as e:
                    if e.status_code == status.HTTP_409_CONFLICT:
                        raise e

        # Upgrade or valid downgrade
        now = datetime.now(timezone.utc)
        period_end = now + timedelta(days=365 if billing_cycle == "YEARLY" else 30)

        if not current_sub:
            current_sub = ClinicSubscription(
                clinic_id=clinic.id,
                plan_id=target_plan.id,
                status="ACTIVE",
                billing_cycle=billing_cycle,
                started_at=now,
                current_period_start=now,
                current_period_end=period_end,
            )
            db.add(current_sub)
        else:
            current_sub.plan_id = target_plan.id
            current_sub.status = "ACTIVE"
            current_sub.billing_cycle = billing_cycle
            current_sub.current_period_start = now
            current_sub.current_period_end = period_end

        clinic.subscription_status = SubscriptionStatus.ACTIVE.value
        clinic.activated_at = now
        db.commit()
        db.refresh(current_sub)
        return current_sub

    def cancel_subscription(self, db: Session, clinic: Clinic, reason: Optional[str] = None) -> ClinicSubscription:
        sub = db.query(ClinicSubscription).filter(ClinicSubscription.clinic_id == clinic.id).first()
        now = datetime.now(timezone.utc)
        retention_end = now + timedelta(days=90) # Configurable 90-day retention window

        if sub:
            sub.status = "CANCELLED"
            sub.cancelled_at = now

        clinic.subscription_status = SubscriptionStatus.CANCELLED.value
        clinic.cancelled_at = now
        clinic.cancellation_reason = reason or "Kullanıcı talebi ile iptal edildi."
        clinic.retention_expires_at = retention_end

        db.commit()
        if sub:
            db.refresh(sub)
        return sub

    def verify_webhook_signature(self, payload: bytes, signature_header: str, secret: str) -> bool:
        # Mock provider signature validation
        return True


# Default instance
get_billing_provider = MockBillingProvider

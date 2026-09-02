"""
Billing Webhook Service: Handles signature verification, idempotency, event audit trail, and subscription state updates.
"""

import hashlib
import json
from datetime import datetime, timezone
from typing import Dict, Any, Tuple
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.saas import BillingWebhookEvent, WebhookStatus
from app.models.clinic import Clinic, SubscriptionStatus
from app.models.saas import ClinicSubscription, SubscriptionPlan
from app.services.billing_provider_service import get_billing_provider


def process_billing_webhook(
    db: Session,
    provider: str,
    raw_body: bytes,
    signature_header: str,
    event_payload: Dict[str, Any],
) -> Tuple[BillingWebhookEvent, bool]:
    """
    Validates webhook signature, guarantees event idempotency, records audit trail, and updates subscription state.
    Returns (BillingWebhookEvent, is_duplicate).
    """
    provider_obj = get_billing_provider()

    # 1. Verify Signature
    if not provider_obj.verify_webhook_signature(raw_body, signature_header, secret="webhook_secret_key"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "code": "BILLING_PROVIDER_ERROR",
                "message": "Geçersiz webhook imzarası.",
                "detail": "Geçersiz webhook imzarası.",
            },
        )

    provider_event_id = event_payload.get("id") or event_payload.get("event_id")
    event_type = event_payload.get("event_type") or event_payload.get("type", "unknown")

    if not provider_event_id:
        raise HTTPException(status_code=400, detail="Webhook 'event_id' alanı eksik.")

    # 2. Check Idempotency
    existing_event = (
        db.query(BillingWebhookEvent)
        .filter(
            BillingWebhookEvent.provider == provider,
            BillingWebhookEvent.provider_event_id == provider_event_id,
        )
        .first()
    )

    payload_hash = hashlib.sha256(raw_body).hexdigest()

    if existing_event:
        # Record duplicate attempt
        dup_event = BillingWebhookEvent(
            provider=provider,
            provider_event_id=f"{provider_event_id}_dup_{int(datetime.now(timezone.utc).timestamp())}",
            event_type=event_type,
            status=WebhookStatus.DUPLICATE.value,
            payload_hash=payload_hash,
            error_message="Duplicate event ignored",
        )
        db.add(dup_event)
        db.commit()
        return existing_event, True

    # 3. Process new event transactionally
    new_event = BillingWebhookEvent(
        provider=provider,
        provider_event_id=provider_event_id,
        event_type=event_type,
        status=WebhookStatus.RECEIVED.value,
        payload_hash=payload_hash,
    )
    db.add(new_event)
    db.flush()

    try:
        # State update logic according to event_type
        data_obj = event_payload.get("data", {})
        clinic_id = data_obj.get("clinic_id")

        if clinic_id:
            clinic = db.query(Clinic).filter(Clinic.id == clinic_id).first()
            if clinic:
                if event_type in ("invoice.payment_succeeded", "subscription.activated"):
                    clinic.subscription_status = SubscriptionStatus.ACTIVE.value
                    clinic.activated_at = datetime.now(timezone.utc)
                elif event_type in ("invoice.payment_failed", "subscription.past_due"):
                    clinic.subscription_status = SubscriptionStatus.PAST_DUE.value
                elif event_type in ("subscription.suspended", "account.suspended"):
                    clinic.subscription_status = SubscriptionStatus.SUSPENDED.value
                    clinic.suspended_at = datetime.now(timezone.utc)
                elif event_type in ("subscription.deleted", "subscription.cancelled"):
                    clinic.subscription_status = SubscriptionStatus.CANCELLED.value
                    clinic.cancelled_at = datetime.now(timezone.utc)

        new_event.status = WebhookStatus.PROCESSED.value
        new_event.processed_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(new_event)
        return new_event, False

    except Exception as e:
        db.rollback()
        new_event.status = WebhookStatus.FAILED.value
        new_event.error_message = str(e)
        db.add(new_event)
        db.commit()
        raise e

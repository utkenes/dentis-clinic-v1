from datetime import datetime, timezone, timedelta
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import func
from fastapi import HTTPException, status

from app.models.clinic import Clinic, SubscriptionStatus
from app.models.user import User
from app.models.patient import Patient
from app.models.patient_preference import PatientPreference
from app.models.communication import (
    CommunicationMessage,
    CommunicationMessageStatus,
    CommunicationAttempt,
    CommunicationChannel,
    CommunicationTemplate,
)
from app.services import (
    audit_service,
    patient_preference_service,
)
from app.services.entitlement_service import (
    check_feature_entitlement,
    check_usage_limit,
)


from app.services.communication_provider_service import (
    get_communication_provider,
    ProviderSendResult,
)


def mask_recipient(recipient: str, channel: str) -> str:
    if not recipient:
        return ""
    if channel.upper() == "EMAIL" and "@" in recipient:
        name, domain = recipient.split("@", 1)
        masked_name = name[0] + "***" if len(name) > 1 else "*"
        return f"{masked_name}@{domain}"
    elif channel.upper() == "SMS" and len(recipient) >= 4:
        return recipient[:3] + " *** *** " + recipient[-2:]
    return recipient[:2] + "***"


def claim_queued_messages(
    db: Session, limit: int = 10
) -> List[CommunicationMessage]:
    """
    Transaction-Safe Worker Claim (SELECT ... FOR UPDATE SKIP LOCKED).
    Birden fazla worker çalışsa dahi iki worker aynı mesajı asla çekemez.
    """
    now_utc = datetime.now(timezone.utc)

    # Dialect safe SKIP LOCKED
    try:
        messages = (
            db.query(CommunicationMessage)
            .filter(
                CommunicationMessage.status == CommunicationMessageStatus.QUEUED.value,
                CommunicationMessage.scheduled_for <= now_utc,
            )
            .with_for_update(skip_locked=True)
            .limit(limit)
            .all()
        )
    except Exception:
        # Fallback for SQLite in test environment
        messages = (
            db.query(CommunicationMessage)
            .filter(
                CommunicationMessage.status == CommunicationMessageStatus.QUEUED.value,
                CommunicationMessage.scheduled_for <= now_utc,
            )
            .limit(limit)
            .all()
        )

    for msg in messages:
        msg.status = CommunicationMessageStatus.PROCESSING.value
        msg.processing_started_at = now_utc

    db.commit()
    return messages


def reset_stale_processing_messages(db: Session, stale_minutes: int = 5) -> int:
    """
    Worker çöktüğünde `PROCESSING` durumunda takılan bayat (stale) mesajları
    otomatik olarak `QUEUED` durumuna geri alarak kurtarır.
    """
    now_utc = datetime.now(timezone.utc)
    threshold = now_utc - timedelta(minutes=stale_minutes)

    stale_messages = (
        db.query(CommunicationMessage)
        .filter(
            CommunicationMessage.status == CommunicationMessageStatus.PROCESSING.value,
            CommunicationMessage.processing_started_at <= threshold,
        )
        .all()
    )

    for msg in stale_messages:
        msg.status = CommunicationMessageStatus.QUEUED.value
        msg.processing_started_at = None

    db.commit()
    return len(stale_messages)


def process_single_message(db: Session, message_id: int) -> CommunicationMessage:
    """
    Tekil bir iletişim mesajını işler:
    1. Klinik subscription durumunu denetler (SUSPENDED / CANCELLED ise CANCELLED yapılır).
    2. Hasta tercihlerini denetler (Devre dışı ise SKIPPED yapılır).
    3. SMS ise Phase 17 entitlement ve tekil kota düşümünü transactional kontrol eder.
    4. Sağlayıcı üzerinden gönderir ve sonucu `CommunicationAttempt` olarak kaydeder.
    """
    msg = db.query(CommunicationMessage).filter(CommunicationMessage.id == message_id).first()
    if not msg:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Mesaj bulunamadı.")

    clinic = db.query(Clinic).filter(Clinic.id == msg.clinic_id).first()
    now_utc = datetime.now(timezone.utc)

    # 1. Tenant Lifecycle Policy Check
    if clinic and clinic.subscription_status in (SubscriptionStatus.SUSPENDED.value, SubscriptionStatus.CANCELLED.value):
        msg.status = CommunicationMessageStatus.CANCELLED.value
        msg.failure_reason = f"TENANT_{clinic.subscription_status}_POLICY"
        db.commit()
        return msg

    patient = db.query(Patient).filter(Patient.id == msg.patient_id).first()
    if not patient:
        msg.status = CommunicationMessageStatus.FAILED.value
        msg.failure_reason = "PATIENT_NOT_FOUND"
        db.commit()
        return msg

    pref = patient_preference_service.get_patient_preference(db, patient)


    # 2. Patient Preference Check
    channel_upper = msg.channel.upper()
    if channel_upper == "EMAIL" and not pref.email_enabled:
        msg.status = CommunicationMessageStatus.SKIPPED.value
        msg.failure_reason = "SKIPPED_BY_PATIENT_EMAIL_PREFERENCE"
        db.commit()
        return msg
    elif channel_upper == "SMS" and not pref.sms_enabled:
        msg.status = CommunicationMessageStatus.SKIPPED.value
        msg.failure_reason = "SKIPPED_BY_PATIENT_SMS_PREFERENCE"
        db.commit()
        return msg
    elif channel_upper == "IN_APP" and not pref.in_app_enabled:
        msg.status = CommunicationMessageStatus.SKIPPED.value
        msg.failure_reason = "SKIPPED_BY_PATIENT_IN_APP_PREFERENCE"
        db.commit()
        return msg

    if msg.appointment_id and not pref.appointment_reminders_enabled:
        msg.status = CommunicationMessageStatus.SKIPPED.value
        msg.failure_reason = "SKIPPED_BY_PATIENT_APPOINTMENT_REMINDER_PREFERENCE"
        db.commit()
        return msg

    # 3. Entitlement & Quota Checks for SMS
    if channel_upper == "SMS":
        try:
            check_feature_entitlement(db, clinic_id=msg.clinic_id, feature_key="sms_notifications")
        except HTTPException as exc:
            msg.status = CommunicationMessageStatus.FAILED.value
            msg.failure_reason = str(exc.detail)
            db.commit()
            return msg

        # Single Quota Deduction Check
        if not msg.quota_consumed:
            try:
                check_usage_limit(db, clinic_id=msg.clinic_id, limit_key="max_monthly_sms", increment=1)
            except HTTPException as exc:
                msg.status = CommunicationMessageStatus.FAILED.value
                msg.failure_reason = "PLAN_LIMIT_EXCEEDED: Aylık SMS kotası aşılmıştır."
                db.commit()
                return msg


    # 4. Provider Dispatch
    recipient = patient.email if channel_upper == "EMAIL" else patient.phone
    msg.recipient_masked = mask_recipient(recipient, channel_upper)

    provider = get_communication_provider(channel_upper)
    attempt_num = len(msg.attempts) + 1

    attempt = CommunicationAttempt(
        message_id=msg.id,
        attempt_number=attempt_num,
        provider=provider.__class__.__name__,
        started_at=now_utc,
        status="RUNNING",
    )
    db.add(attempt)
    db.flush()

    res = provider.send_message(
        recipient=recipient,
        subject=msg.subject,
        body=msg.body_snapshot,
        channel=channel_upper,
    )

    attempt.completed_at = datetime.now(timezone.utc)

    if res["status"] == ProviderSendResult.SUCCESS:
        attempt.status = "SUCCESS"
        attempt.provider_message_id = res.get("provider_message_id")
        msg.status = CommunicationMessageStatus.SENT.value
        msg.sent_at = datetime.now(timezone.utc)

        # Mark quota consumed ONLY ONCE upon provider acceptance
        if channel_upper == "SMS" and not msg.quota_consumed:
            msg.quota_consumed = True


    else:
        attempt.status = res["status"]
        attempt.error_code = res.get("error_code")
        attempt.error_message_safe = res.get("error_message_safe")

        if attempt_num >= 3 or res["status"] == ProviderSendResult.PERMANENT_FAILURE:
            msg.status = CommunicationMessageStatus.FAILED.value
            msg.failed_at = datetime.now(timezone.utc)
            msg.failure_reason = res.get("error_message_safe") or "Gönderim başarısız."
        else:
            msg.status = CommunicationMessageStatus.QUEUED.value  # Schedule retry

    db.commit()
    return msg

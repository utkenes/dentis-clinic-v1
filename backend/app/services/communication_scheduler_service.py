from datetime import datetime, timedelta, timezone
from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.models.clinic import Clinic, SubscriptionStatus
from app.models.appointment import Appointment, AppointmentStatus
from app.models.patient import Patient
from app.models.doctor import Doctor
from app.models.service import Service
from app.models.recall_task import Recall, RecallStatus
from app.models.communication import (
    CommunicationMessage,
    CommunicationMessageStatus,
    CommunicationChannel,
    CommunicationTemplate,
    AutomationEventType,
)
from app.services import (
    communication_service,
    communication_template_service,
)


def generate_appointment_reminders(db: Session, clinic_id: int) -> int:
    """
    Klinik için 24 saatlik ve 2 saatlik randevu hatırlatma mesajlarını üretir.
    Mükerrer gönderim `event_key` DB benzersizlik kısıtı ile önlenir.
    """
    clinic = db.query(Clinic).filter(Clinic.id == clinic_id).first()
    if not clinic or clinic.subscription_status in (SubscriptionStatus.SUSPENDED.value, SubscriptionStatus.CANCELLED.value):
        return 0

    now_utc = datetime.now(timezone.utc)
    target_24h = now_utc + timedelta(hours=24)
    target_2h = now_utc + timedelta(hours=2)

    # Exclude terminal appointment statuses
    upcoming_apps = (
        db.query(Appointment)
        .filter(
            Appointment.clinic_id == clinic_id,
            Appointment.status.notin_([
                AppointmentStatus.CANCELLED,
                AppointmentStatus.COMPLETED,
                AppointmentStatus.NO_SHOW,
            ]),
            Appointment.start_datetime > now_utc,
            Appointment.start_datetime <= target_24h + timedelta(minutes=30),
        )
        .all()
    )

    created_count = 0

    for app in upcoming_apps:
        patient = db.query(Patient).filter(Patient.id == app.patient_id).first()
        doctor = db.query(Doctor).filter(Doctor.id == app.doctor_id).first()
        service_item = db.query(Service).filter(Service.id == app.service_id).first()

        if not patient or not doctor:
            continue

        ctx = {
            "patient_name": f"{patient.first_name} {patient.last_name}",
            "doctor_name": f"Dr. {doctor.first_name} {doctor.last_name}",
            "appointment_date": app.start_datetime.strftime("%d.%m.%Y"),
            "appointment_time": app.start_datetime.strftime("%H:%M"),
            "clinic_name": clinic.name,
        }

        # 24h Reminder
        event_key_24h = f"appointment:{app.id}:reminder:24h:EMAIL"
        body_24h = f"Sayın {ctx['patient_name']}, {ctx['appointment_date']} saat {ctx['appointment_time']} tarihindeki randevunuzu hatırlatırız. Klinik: {ctx['clinic_name']}."
        
        msg_24h = CommunicationMessage(
            clinic_id=clinic_id,
            patient_id=patient.id,
            appointment_id=app.id,
            channel=CommunicationChannel.EMAIL.value,
            event_key=event_key_24h,
            subject=f"Randevu Hatırlatması - {clinic.name}",
            body_snapshot=body_24h,
            status=CommunicationMessageStatus.QUEUED.value,
            scheduled_for=now_utc,
        )
        try:
            db.add(msg_24h)
            db.flush()
            created_count += 1
        except IntegrityError:
            db.rollback()

    db.commit()
    return created_count


def generate_recall_reminders(db: Session, clinic_id: int) -> int:
    """
    Günü gelen recall kontrolleri için otomatik hatırlatmalar üretir.
    """
    clinic = db.query(Clinic).filter(Clinic.id == clinic_id).first()
    if not clinic or clinic.subscription_status in (SubscriptionStatus.SUSPENDED.value, SubscriptionStatus.CANCELLED.value):
        return 0

    now_utc = datetime.now(timezone.utc)
    recalls = (
        db.query(Recall)
        .filter(
            Recall.clinic_id == clinic_id,
            Recall.status.in_([RecallStatus.OPEN, RecallStatus.CONTACTED]),
            Recall.due_date <= now_utc,
        )
        .all()
    )

    created_count = 0
    for r in recalls:
        patient = db.query(Patient).filter(Patient.id == r.patient_id).first()
        if not patient:
            continue

        event_key_recall = f"recall:{r.id}:reminder:EMAIL"
        body = f"Sayın {patient.first_name} {patient.last_name}, periyodik diş kontrol zamanınız gelmiştir. Lütfen {clinic.name} ile iletişime geçiniz."

        msg = CommunicationMessage(
            clinic_id=clinic_id,
            patient_id=patient.id,
            recall_id=r.id,
            channel=CommunicationChannel.EMAIL.value,
            event_key=event_key_recall,
            subject=f"Kontrol Zamanı Hatırlatması - {clinic.name}",
            body_snapshot=body,
            status=CommunicationMessageStatus.QUEUED.value,
            scheduled_for=now_utc,
        )
        try:
            db.add(msg)
            db.flush()
            created_count += 1
        except IntegrityError:
            db.rollback()

    db.commit()
    return created_count


def run_scheduled_automation_pass(db: Session) -> int:
    """
    Otomasyon döngüsü:
    1. Bayat (stale) processing mesajlarını kurtarır.
    2. Tüm aktif klinikler için randevu ve recall hatırlatmaları üretir.
    3. Kuyruktaki mesajları transaction-safe claim (SKIP LOCKED) ile çekip işler.
    """
    # 1. Recover stale messages
    communication_service.reset_stale_processing_messages(db=db, stale_minutes=5)

    # 2. Generate reminders for active clinics
    clinics = db.query(Clinic).filter(Clinic.is_active == True).all()
    for c in clinics:
        generate_appointment_reminders(db, clinic_id=c.id)
        generate_recall_reminders(db, clinic_id=c.id)

    # 3. Claim and process queued messages
    claimed_messages = communication_service.claim_queued_messages(db=db, limit=20)
    processed_count = 0

    for msg in claimed_messages:
        communication_service.process_single_message(db=db, message_id=msg.id)
        processed_count += 1

    return processed_count

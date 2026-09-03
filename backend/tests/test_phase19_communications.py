import pytest
from datetime import datetime, timedelta, timezone
from fastapi import status
from app.models.user import UserRole
from app.models.clinic import Clinic, SubscriptionStatus
from app.models.communication import CommunicationTemplate, CommunicationChannel, CommunicationMessage, CommunicationMessageStatus
from app.services import (
    communication_template_service,
    communication_service,
    communication_scheduler_service,
    entitlement_service,
)



@pytest.fixture
def setup_comm_data(test_db):
    db = test_db

    clinic = Clinic(
        name="Phase 19 Comm Clinic",
        slug="p19-comm-clinic",
        subscription_status=SubscriptionStatus.ACTIVE.value,
        timezone="Europe/Istanbul",
    )
    db.add(clinic)
    db.commit()

    entitlement_service.seed_subscription_plans_if_needed(db)
    from app.models.saas import SubscriptionPlan, PlanCode
    enterprise_plan = db.query(SubscriptionPlan).filter(SubscriptionPlan.code == PlanCode.ENTERPRISE.value).first()
    sub = entitlement_service.get_clinic_subscription(db, clinic.id)
    sub.plan_id = enterprise_plan.id
    db.commit()



    from app.models.user import User, UserRole
    admin = User(
        email="comm_admin@clinic.com",
        password_hash="hashed_secret",
        role=UserRole.ADMIN,
        clinic_id=clinic.id,
        is_active=True,
    )
    db.add(admin)

    pat_user = User(
        email="mehmet.hasta@example.com",
        password_hash="hashed_secret",
        role=UserRole.PATIENT,
        clinic_id=clinic.id,
        is_active=True,
    )

    db.add(pat_user)
    db.commit()


    from app.models.patient import Patient
    patient = Patient(
        clinic_id=clinic.id,
        user_id=pat_user.id,
        first_name="Mehmet",
        last_name="Hasta",
        email="mehmet.hasta@example.com",
        phone="+905551234567",
    )

    db.add(patient)
    db.commit()

    template = CommunicationTemplate(
        clinic_id=clinic.id,
        code="APPT_REMINDER_TEST",
        channel=CommunicationChannel.EMAIL.value,
        event_type="APPOINTMENT_REMINDER",
        name="Randevu Hatırlatması",
        subject="Randevunuz Var",
        body="Sayın {{patient_name}}, randevunuz {{appointment_date}} saat {{appointment_time}} tarihindedir.",
        is_active=True,
    )
    db.add(template)
    db.commit()

    return {
        "clinic": clinic,
        "admin": admin,
        "patient": patient,
        "template": template,
    }


def test_template_rendering_allowlist(setup_comm_data):
    data = setup_comm_data
    ctx = {
        "patient_name": "Mehmet Hasta",
        "appointment_date": "10.10.2026",
        "appointment_time": "14:00",
    }
    rendered = communication_template_service.validate_and_render_template(
        data["template"].body, ctx
    )
    assert "Sayın Mehmet Hasta" in rendered
    assert "10.10.2026 saat 14:00" in rendered


def test_unknown_template_variable_raises_error(setup_comm_data):
    invalid_body = "Sayın {{patient_name}}, şifreniz: {{invalid_secret}}"
    with pytest.raises(Exception) as exc_info:
        communication_template_service.validate_and_render_template(invalid_body, {"patient_name": "Test"})
    assert "TEMPLATE_VARIABLE_INVALID" in str(exc_info.value.detail)


def test_communication_queue_and_dispatch(setup_comm_data, test_db):
    db = test_db
    data = setup_comm_data

    now_utc = datetime.now(timezone.utc)
    msg = CommunicationMessage(
        clinic_id=data["clinic"].id,
        patient_id=data["patient"].id,
        channel=CommunicationChannel.EMAIL.value,
        event_key=f"test_evt_{data['patient'].id}",
        subject="Test E-Posta",
        body_snapshot="Sayın Mehmet Hasta, test mesajı.",
        status=CommunicationMessageStatus.QUEUED.value,
        scheduled_for=now_utc - timedelta(minutes=1),
    )
    db.add(msg)
    db.commit()

    # Worker Claim
    claimed = communication_service.claim_queued_messages(db, limit=10)
    assert len(claimed) == 1
    assert claimed[0].id == msg.id
    assert claimed[0].status == CommunicationMessageStatus.PROCESSING.value

    # Process Single
    processed = communication_service.process_single_message(db, msg.id)
    assert processed.status == CommunicationMessageStatus.SENT.value
    assert processed.sent_at is not None
    assert len(processed.attempts) == 1
    assert processed.attempts[0].status == "SUCCESS"

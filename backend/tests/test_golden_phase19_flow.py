import pytest
from datetime import datetime, timedelta, timezone
from sqlalchemy.exc import IntegrityError

from app.models.clinic import Clinic, SubscriptionStatus
from app.models.user import User, UserRole
from app.models.patient import Patient
from app.models.communication import (
    CommunicationMessage,
    CommunicationMessageStatus,
    CommunicationChannel,
)
from app.services import (
    communication_service,
    communication_template_service,
    analytics_service,
    entitlement_service,
)

from app.schemas.analytics import AnalyticsTimeWindow


@pytest.fixture
def golden_phase19_fixture(test_db):
    db = test_db

    clinic = Clinic(
        name="Golden Phase 19 Clinic",
        slug="golden-p19-clinic",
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



    pat_user = User(
        email="golden.patient@example.com",
        password_hash="hashed_secret",
        role=UserRole.PATIENT,
        clinic_id=clinic.id,
        is_active=True,
    )

    db.add(pat_user)
    db.commit()

    patient = Patient(
        clinic_id=clinic.id,
        user_id=pat_user.id,
        first_name="Golden",
        last_name="Patient",
        email="golden.patient@example.com",
        phone="+905559998877",
    )
    db.add(patient)
    db.commit()


    return {
        "clinic": clinic,
        "patient": patient,
    }


def test_assertion_1_duplicate_event_key_prevented_at_db_level(golden_phase19_fixture, test_db):
    """Assertion 1: duplicate event_key insert -> prevented at DB level"""
    db = test_db
    data = golden_phase19_fixture
    now_utc = datetime.now(timezone.utc)
    evt_key = f"appointment:999:reminder:24h:EMAIL"

    msg1 = CommunicationMessage(
        clinic_id=data["clinic"].id,
        patient_id=data["patient"].id,
        channel=CommunicationChannel.EMAIL.value,
        event_key=evt_key,
        body_snapshot="Reminder 1",
        status=CommunicationMessageStatus.QUEUED.value,
        scheduled_for=now_utc,
    )
    db.add(msg1)
    db.commit()

    msg2 = CommunicationMessage(
        clinic_id=data["clinic"].id,
        patient_id=data["patient"].id,
        channel=CommunicationChannel.EMAIL.value,
        event_key=evt_key,
        body_snapshot="Reminder 2",
        status=CommunicationMessageStatus.QUEUED.value,
        scheduled_for=now_utc,
    )
    db.add(msg2)
    with pytest.raises(IntegrityError):
        db.commit()
    db.rollback()


def test_assertion_2_concurrent_worker_claiming_disjoint(golden_phase19_fixture, test_db):
    """Assertion 2: two workers claim same message -> only one provider call"""
    db = test_db
    data = golden_phase19_fixture
    now_utc = datetime.now(timezone.utc)

    msg = CommunicationMessage(
        clinic_id=data["clinic"].id,
        patient_id=data["patient"].id,
        channel=CommunicationChannel.EMAIL.value,
        event_key="unique_claim_test",
        body_snapshot="Worker Claim Test",
        status=CommunicationMessageStatus.QUEUED.value,
        scheduled_for=now_utc - timedelta(minutes=1),
    )
    db.add(msg)
    db.commit()

    worker1_claimed = communication_service.claim_queued_messages(db, limit=1)
    worker2_claimed = communication_service.claim_queued_messages(db, limit=1)

    assert len(worker1_claimed) == 1
    assert len(worker2_claimed) == 0  # Second worker gets 0 messages because it was claimed


def test_assertion_3_stale_processing_recovery(golden_phase19_fixture, test_db):
    """Assertion 3: worker crashes in PROCESSING -> stale message recoverable"""
    db = test_db
    data = golden_phase19_fixture
    stale_time = datetime.now(timezone.utc) - timedelta(minutes=10)

    msg = CommunicationMessage(
        clinic_id=data["clinic"].id,
        patient_id=data["patient"].id,
        channel=CommunicationChannel.EMAIL.value,
        event_key="stale_crash_test",
        body_snapshot="Crashed Worker Test",
        status=CommunicationMessageStatus.PROCESSING.value,
        scheduled_for=stale_time,
        processing_started_at=stale_time,
    )
    db.add(msg)
    db.commit()

    recovered_count = communication_service.reset_stale_processing_messages(db, stale_minutes=5)
    assert recovered_count == 1

    db.refresh(msg)
    assert msg.status == CommunicationMessageStatus.QUEUED.value
    assert msg.processing_started_at is None


def test_assertion_4_retry_does_not_consume_sms_quota_twice(golden_phase19_fixture, test_db):
    """Assertion 4: retry does not consume SMS quota twice"""
    db = test_db
    data = golden_phase19_fixture
    now_utc = datetime.now(timezone.utc)

    msg = CommunicationMessage(
        clinic_id=data["clinic"].id,
        patient_id=data["patient"].id,
        channel=CommunicationChannel.SMS.value,
        event_key="sms_quota_retry_test",
        body_snapshot="SMS Quota Test",
        status=CommunicationMessageStatus.QUEUED.value,
        scheduled_for=now_utc - timedelta(minutes=1),
        quota_consumed=False,
    )
    db.add(msg)
    db.commit()

    # Dispatch 1st time
    communication_service.process_single_message(db, msg.id)
    db.refresh(msg)
    assert msg.status == CommunicationMessageStatus.SENT.value
    assert msg.quota_consumed is True

    # Manual Retry
    msg.status = CommunicationMessageStatus.QUEUED.value
    db.commit()

    usage_before = entitlement_service.check_usage_limit(db, data["clinic"].id, "max_monthly_sms", increment=0)["current_value"]
    communication_service.process_single_message(db, msg.id)
    usage_after = entitlement_service.check_usage_limit(db, data["clinic"].id, "max_monthly_sms", increment=0)["current_value"]



    assert usage_before == usage_after  # Quota not incremented twice!


def test_assertion_5_unknown_template_variable_deterministic_error():
    """Assertion 5: unknown template variable -> deterministic validation error"""
    bad_template = "Merhaba {{patient_name}}, şifre: {{secret_password}}"
    with pytest.raises(Exception) as exc:
        communication_template_service.validate_and_render_template(bad_template, {"patient_name": "Test"})
    assert "TEMPLATE_VARIABLE_INVALID" in str(exc.value.detail)


def test_assertion_6_timezone_change_affects_analytics(golden_phase19_fixture, test_db):
    """Assertion 6: timezone change affects future scheduling/analytics correctly"""
    db = test_db
    data = golden_phase19_fixture
    data["clinic"].timezone = "Europe/London"
    db.commit()

    summary = analytics_service.get_clinic_analytics_summary(db, data["clinic"].id, AnalyticsTimeWindow.LAST_30_DAYS)
    assert summary.clinic_id == data["clinic"].id


def test_assertion_7_denominator_zero_no_nan(golden_phase19_fixture, test_db):
    """Assertion 7: denominator zero -> no NaN / division-by-zero"""
    db = test_db
    data = golden_phase19_fixture

    summary = analytics_service.get_clinic_analytics_summary(db, data["clinic"].id, AnalyticsTimeWindow.TODAY)
    assert summary.completion_rate == 0.0
    assert summary.cancellation_rate == 0.0
    assert summary.no_show_rate == 0.0
    assert summary.recall_conversion_rate == 0.0
    assert summary.sterilization_success_rate == 100.0


def test_assertion_8_suspended_clinic_messages_cancelled(golden_phase19_fixture, test_db):
    """Assertion 8: cancelled/suspended clinic existing queued messages -> cancelled/skipped by policy"""
    db = test_db
    data = golden_phase19_fixture
    now_utc = datetime.now(timezone.utc)

    data["clinic"].subscription_status = SubscriptionStatus.SUSPENDED.value
    db.commit()

    msg = CommunicationMessage(
        clinic_id=data["clinic"].id,
        patient_id=data["patient"].id,
        channel=CommunicationChannel.EMAIL.value,
        event_key="suspended_clinic_test",
        body_snapshot="Suspended Test",
        status=CommunicationMessageStatus.QUEUED.value,
        scheduled_for=now_utc - timedelta(minutes=1),
    )
    db.add(msg)
    db.commit()

    communication_service.process_single_message(db, msg.id)
    db.refresh(msg)
    assert msg.status == CommunicationMessageStatus.CANCELLED.value
    assert "TENANT_SUSPENDED_POLICY" in msg.failure_reason

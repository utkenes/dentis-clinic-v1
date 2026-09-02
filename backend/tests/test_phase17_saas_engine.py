import pytest
from datetime import datetime, timezone, timedelta
from fastapi import status
from sqlalchemy.orm import Session

from app.models.clinic import Clinic, SubscriptionStatus, OnboardingStatus
from app.models.user import User, UserRole
from app.models.doctor import Doctor
from app.models.saas import (
    SubscriptionPlan,
    ClinicSubscription,
    PlanCode,
    BillingWebhookEvent,
    StaffInvitation,
)
from app.core.security import sifre_hashle, erisim_tokeni_olustur
from app.services import (
    entitlement_service,
    billing_provider_service,
    webhook_service,
    invitation_service,
    onboarding_service,
    platform_metrics_service,
)


def get_auth_header(user: User) -> dict:
    token = erisim_tokeni_olustur({"sub": str(user.id), "role": user.role.value, "clinic_id": user.clinic_id})
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def setup_phase17_data(test_db: Session):
    db = test_db
    entitlement_service.seed_subscription_plans_if_needed(db)

    # 1. Clinic
    clinic = Clinic(
        name="Phase17 Enterprise SaaS Clinic",
        slug="phase17-saas-clinic",
        registration_code="REG-P17",
        address="Istanbul",
        phone="02125559999",
        subscription_status=SubscriptionStatus.TRIAL.value,
        onboarding_status=OnboardingStatus.NOT_STARTED.value,
        is_active=True,
    )
    db.add(clinic)
    db.flush()

    # 2. Users
    owner_user = User(
        email="owner_p17@dentis.com",
        password_hash=sifre_hashle("Owner123!"),
        role=UserRole.CLINIC_OWNER,
        clinic_id=clinic.id,
        is_active=True,
    )
    admin_user = User(
        email="admin_p17@dentis.com",
        password_hash=sifre_hashle("Admin123!"),
        role=UserRole.ADMIN,
        clinic_id=clinic.id,
        is_active=True,
    )
    doctor_user = User(
        email="doctor_p17@dentis.com",
        password_hash=sifre_hashle("Doctor123!"),
        role=UserRole.DOCTOR,
        clinic_id=clinic.id,
        is_active=True,
    )
    platform_admin = User(
        email="platform_admin@dentis.com",
        password_hash=sifre_hashle("Platform123!"),
        role=UserRole.PLATFORM_ADMIN,
        clinic_id=None,
        is_active=True,
    )
    db.add_all([owner_user, admin_user, doctor_user, platform_admin])
    db.flush()

    # 3. Doctor
    doctor = Doctor(
        clinic_id=clinic.id,
        user_id=doctor_user.id,
        first_name="Mehmet",
        last_name="Demir",
        specialty="Ortodonti",
        is_active=True,
    )
    db.add(doctor)
    db.flush()

    # 4. Subscription
    trial_plan = db.query(SubscriptionPlan).filter(SubscriptionPlan.code == PlanCode.FREE_TRIAL.value).first()
    now = datetime.now(timezone.utc)
    sub = ClinicSubscription(
        clinic_id=clinic.id,
        plan_id=trial_plan.id,
        status="TRIAL",
        billing_cycle="MONTHLY",
        started_at=now,
        current_period_start=now,
        current_period_end=now + timedelta(days=14),
    )
    db.add(sub)
    db.commit()

    return {
        "clinic": clinic,
        "owner_user": owner_user,
        "admin_user": admin_user,
        "doctor_user": doctor_user,
        "platform_admin": platform_admin,
        "doctor": doctor,
        "subscription": sub,
    }


def test_tenant_lifecycle_and_past_due_grace_period(client, setup_phase17_data, test_db: Session):
    db = test_db
    data = setup_phase17_data
    clinic = data["clinic"]
    owner_headers = get_auth_header(data["owner_user"])

    # 1. PAST_DUE state: normal clinical mutations continue, plan expansion is blocked
    clinic.subscription_status = SubscriptionStatus.PAST_DUE.value
    db.commit()

    # Create doctor during PAST_DUE (Normal operation allowed in grace period)
    res_pat = client.post(
        "/api/v1/admin/doctors",
        json={"first_name": "Ayse", "last_name": "Kaya", "specialty": "Pedodonti"},
        headers=owner_headers,
    )
    assert res_pat.status_code == status.HTTP_201_CREATED

    # 2. SUSPENDED state: mutations blocked with TENANT_SUSPENDED (403)
    clinic.subscription_status = SubscriptionStatus.SUSPENDED.value
    clinic.suspended_at = datetime.now(timezone.utc)
    db.commit()

    res_mut = client.post(
        "/api/v1/admin/doctors",
        json={"first_name": "Blocked", "last_name": "Doctor", "specialty": "Endodonti"},
        headers=owner_headers,
    )
    assert res_mut.status_code == status.HTTP_403_FORBIDDEN
    assert "TENANT_SUSPENDED" in str(res_mut.json())

    # Read/GET operations allowed during SUSPENDED
    res_get = client.get("/api/v1/admin/subscription/entitlements", headers=owner_headers)
    assert res_get.status_code == status.HTTP_200_OK

    # 3. CANCELLED state: mutations blocked with TENANT_CANCELLED (403)
    clinic.subscription_status = SubscriptionStatus.CANCELLED.value
    clinic.cancelled_at = datetime.now(timezone.utc)
    clinic.retention_expires_at = datetime.now(timezone.utc) + timedelta(days=90)
    db.commit()

    res_can_mut = client.post(
        "/api/v1/admin/doctors",
        json={"first_name": "Cancelled", "last_name": "Doctor", "specialty": "Periodonti"},
        headers=owner_headers,
    )

    assert res_can_mut.status_code == status.HTTP_403_FORBIDDEN
    assert "TENANT_CANCELLED" in str(res_can_mut.json())


def test_feature_entitlements_and_quota_checking(client, setup_phase17_data, test_db: Session):
    db = test_db
    data = setup_phase17_data
    owner_headers = get_auth_header(data["owner_user"])

    # Fetch entitlements overview
    res_ent = client.get("/api/v1/admin/subscription/entitlements", headers=owner_headers)
    assert res_ent.status_code == status.HTTP_200_OK
    data_json = res_ent.json()
    assert "features" in data_json
    assert "quotas" in data_json
    assert data_json["quotas"]["max_doctors"]["current_value"] == 1


def test_mock_billing_provider_and_webhook_idempotency(client, setup_phase17_data, test_db: Session):
    db = test_db
    data = setup_phase17_data
    clinic = data["clinic"]

    payload = {
        "id": "evt_test_12345",
        "event_type": "invoice.payment_succeeded",
        "data": {"clinic_id": clinic.id},
    }

    # 1. First webhook processing
    res1 = client.post("/api/v1/billing/webhooks/mock", json=payload)
    assert res1.status_code == status.HTTP_200_OK
    assert res1.json()["is_duplicate"] is False

    # Verify status updated to ACTIVE
    db.refresh(clinic)
    assert clinic.subscription_status == SubscriptionStatus.ACTIVE.value

    # 2. Duplicate webhook attempt (idempotency test)
    res2 = client.post("/api/v1/billing/webhooks/mock", json=payload)
    assert res2.status_code == status.HTTP_200_OK
    assert res2.json()["is_duplicate"] is True


def test_plan_upgrade_and_downgrade_conflict(client, setup_phase17_data, test_db: Session):
    db = test_db
    data = setup_phase17_data
    clinic = data["clinic"]
    owner_headers = get_auth_header(data["owner_user"])

    # 1. Upgrade to PROFESSIONAL
    res_up = client.post(
        "/api/v1/admin/subscription/change-plan",
        json={"target_plan_code": PlanCode.PROFESSIONAL.value, "billing_cycle": "MONTHLY"},
        headers=owner_headers,
    )
    assert res_up.status_code == status.HTTP_200_OK
    assert res_up.json()["plan_code"] == PlanCode.PROFESSIONAL.value

    # Add 4 additional doctors (total 5 doctors)
    for i in range(4):
        u = User(email=f"doc_extra_{i}@dentis.com", password_hash=sifre_hashle("Pass123!"), role=UserRole.DOCTOR, clinic_id=clinic.id)
        db.add(u)
        db.flush()
        d = Doctor(clinic_id=clinic.id, user_id=u.id, first_name=f"Doc{i}", last_name="Test", specialty="General")
        db.add(d)
    db.commit()

    # 2. Attempt Downgrade to STARTER (STARTER limit max_doctors = 3, current doctors = 5)
    res_down = client.post(
        "/api/v1/admin/subscription/change-plan",
        json={"target_plan_code": PlanCode.STARTER.value, "billing_cycle": "MONTHLY"},
        headers=owner_headers,
    )
    assert res_down.status_code == status.HTTP_409_CONFLICT
    assert "DOWNGRADE_LIMIT_CONFLICT" in str(res_down.json())


def test_clinic_onboarding_wizard(client, setup_phase17_data, test_db: Session):
    data = setup_phase17_data
    admin_headers = get_auth_header(data["admin_user"])

    # 1. Get status
    res_status = client.get("/api/v1/admin/onboarding/status", headers=admin_headers)
    assert res_status.status_code == status.HTTP_200_OK
    assert res_status.json()["onboarding_status"] == OnboardingStatus.NOT_STARTED.value

    # 2. Update step 3
    res_step = client.post(
        "/api/v1/admin/onboarding/step/3",
        json={"step_number": 3, "step_data": {"primary_color": "#10B981"}},
        headers=admin_headers,
    )
    assert res_step.status_code == status.HTTP_200_OK
    assert res_step.json()["onboarding_step"] == 3

    # 3. Complete onboarding (Idempotent)
    res_comp = client.post("/api/v1/admin/onboarding/complete", headers=admin_headers)
    assert res_comp.status_code == status.HTTP_200_OK
    assert res_comp.json()["is_completed"] is True


def test_staff_invitation_flow(client, setup_phase17_data, test_db: Session):
    data = setup_phase17_data
    admin_headers = get_auth_header(data["admin_user"])

    # 1. Create invitation
    invite_payload = {"email": "new_staff@dentis.com", "role": UserRole.STAFF.value}
    res_inv = client.post("/api/v1/admin/staff/invitations", json=invite_payload, headers=admin_headers)
    assert res_inv.status_code == status.HTTP_200_OK
    inv_data = res_inv.json()
    assert inv_data["email"] == "new_staff@dentis.com"

    # 2. List pending
    res_list = client.get("/api/v1/admin/staff/invitations", headers=admin_headers)
    assert res_list.status_code == status.HTTP_200_OK
    assert len(res_list.json()) >= 1


def test_platform_admin_metrics_and_tenant_management(client, setup_phase17_data, test_db: Session):
    data = setup_phase17_data
    platform_headers = get_auth_header(data["platform_admin"])

    # 1. Get SaaS aggregate metrics
    res_metrics = client.get("/api/v1/platform/metrics", headers=platform_headers)
    assert res_metrics.status_code == status.HTTP_200_OK
    m_json = res_metrics.json()
    assert m_json["total_clinics"] >= 1

    # 2. List all clinics
    res_clinics = client.get("/api/v1/platform/clinics", headers=platform_headers)
    assert res_clinics.status_code == status.HTTP_200_OK
    assert res_clinics.json()["total"] >= 1

    # 3. Update clinic status to SUSPENDED
    res_suspend = client.post(
        f"/api/v1/platform/clinics/{data['clinic'].id}/status",
        json={"new_status": SubscriptionStatus.SUSPENDED.value, "reason": "Platform Audit"},
        headers=platform_headers,
    )
    assert res_suspend.status_code == status.HTTP_200_OK
    assert res_suspend.json()["subscription_status"] == SubscriptionStatus.SUSPENDED.value

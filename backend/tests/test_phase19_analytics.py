import pytest
from datetime import datetime, timedelta, timezone
from fastapi import status
from app.models.user import User, UserRole
from app.models.appointment import Appointment, AppointmentStatus
from app.models.clinic import Clinic, SubscriptionStatus
from app.schemas.analytics import AnalyticsTimeWindow
from app.services import analytics_service, entitlement_service







@pytest.fixture
def setup_phase19_analytics_data(test_db):
    db = test_db

    # 1. Create Clinic with active entitlement
    clinic = Clinic(
        name="Phase 19 Analytics Clinic",
        slug="p19-analytics-clinic",
        subscription_status=SubscriptionStatus.ACTIVE.value,
        timezone="Europe/Istanbul",
    )
    db.add(clinic)
    db.commit()
    db.refresh(clinic)

    # Entitlements
    entitlement_service.seed_subscription_plans_if_needed(db)
    from app.models.saas import SubscriptionPlan, PlanCode
    enterprise_plan = db.query(SubscriptionPlan).filter(SubscriptionPlan.code == PlanCode.ENTERPRISE.value).first()
    sub = entitlement_service.get_clinic_subscription(db, clinic.id)
    sub.plan_id = enterprise_plan.id
    db.commit()



    # Admin User
    admin = User(
        email="p19_admin@clinic.com",
        password_hash="hashed_secret",
        role=UserRole.ADMIN,
        clinic_id=clinic.id,
        is_active=True,
    )
    db.add(admin)

    # Doctor User
    doc_user = User(
        email="p19_doctor@clinic.com",
        password_hash="hashed_secret",
        role=UserRole.DOCTOR,
        clinic_id=clinic.id,
        is_active=True,
    )
    db.add(doc_user)
    db.commit()


    from app.models.doctor import Doctor
    from app.models.patient import Patient
    from app.models.service import Service

    doctor = Doctor(
        clinic_id=clinic.id,
        user_id=doc_user.id,
        first_name="Mehmet",
        last_name="Doctor",
        specialty="General",
        is_active=True,
    )
    db.add(doctor)

    pat_user = User(
        email="ali.veli@example.com",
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
        first_name="Ali",
        last_name="Veli",
        email="ali.veli@example.com",
        phone="+905551234567",
    )

    db.add(patient)


    service = Service(
        clinic_id=clinic.id,
        name="Dolgu",
        duration_minutes=30,
        is_active=True,
    )

    db.add(service)
    db.commit()

    # Create appointments
    now_utc = datetime.now(timezone.utc)
    app1 = Appointment(
        clinic_id=clinic.id,
        patient_id=patient.id,
        doctor_id=doctor.id,
        service_id=service.id,
        start_datetime=now_utc - timedelta(days=2),
        end_datetime=now_utc - timedelta(days=2) + timedelta(minutes=30),
        status=AppointmentStatus.COMPLETED,
        arrived_at=now_utc - timedelta(days=2, minutes=10),
        treatment_started_at=now_utc - timedelta(days=2),
        completed_at=now_utc - timedelta(days=2) + timedelta(minutes=30),
    )

    app2 = Appointment(
        clinic_id=clinic.id,
        patient_id=patient.id,
        doctor_id=doctor.id,
        service_id=service.id,
        start_datetime=now_utc - timedelta(days=1),
        end_datetime=now_utc - timedelta(days=1) + timedelta(minutes=30),
        status=AppointmentStatus.NO_SHOW,
    )
    db.add_all([app1, app2])
    db.commit()

    return {
        "clinic": clinic,
        "admin": admin,
        "doctor_user": doc_user,
        "doctor": doctor,
        "patient": patient,
    }


def get_auth_header(client, user):
    from app.core.security import erisim_tokeni_olustur
    token = erisim_tokeni_olustur(veri={"sub": str(user.id), "clinic_id": user.clinic_id, "role": user.role.value, "auth_version": user.auth_version})
    return {"Authorization": f"Bearer {token}"}



def test_clinic_analytics_summary(client, setup_phase19_analytics_data, test_db):
    data = setup_phase19_analytics_data
    headers = get_auth_header(client, data["admin"])

    res = client.get("/api/v1/admin/analytics/summary?time_window=LAST_30_DAYS", headers=headers)
    assert res.status_code == status.HTTP_200_OK
    summary = res.json()
    assert summary["total_appointments"] == 2
    assert summary["completed_appointments"] == 1
    assert summary["no_show_appointments"] == 1
    assert summary["completion_rate"] == 50.0
    assert summary["no_show_rate"] == 50.0


def test_doctor_personal_analytics_scope(client, setup_phase19_analytics_data, test_db):
    data = setup_phase19_analytics_data
    headers_doctor = get_auth_header(client, data["doctor_user"])

    res = client.get("/api/v1/doctor/analytics", headers=headers_doctor)
    assert res.status_code == status.HTTP_200_OK
    metric = res.json()
    assert metric["doctor_id"] == data["doctor"].id
    assert metric["total_appointments"] == 2

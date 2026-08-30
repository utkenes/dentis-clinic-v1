import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.user import User, UserRole
from app.models.doctor import Doctor
from app.models.patient import Patient
from app.models.appointment import Appointment, AppointmentStatus
from app.core.security import sifre_hashle, erisim_tokeni_olustur


def test_doctor_patients_list_and_overview_lazy_tabs(client: TestClient, test_db: Session):
    db = test_db
    """
    Doktor hastalarım çalışma alanı listeleme, izolasyon ve lazy tab endpoint testleri.
    """
    # 1. Doktor Kullanıcısı ve Profili
    doc_user = User(
        clinic_id=1,
        email="test_doc_workspace@baldental.com",
        password_hash=sifre_hashle("Pass123!"),
        role=UserRole.DOCTOR,
        is_active=True,
    )
    db.add(doc_user)
    db.flush()

    doctor = Doctor(
        clinic_id=1,
        user_id=doc_user.id,
        first_name="Mehmet",
        last_name="Test",
        specialty="Genel Diş",
        is_active=True,
    )
    db.add(doctor)
    db.flush()

    # 2. Hasta ve Randevu
    p_user = User(
        clinic_id=1,
        email="test_pat_workspace@baldental.com",
        password_hash=sifre_hashle("Pass123!"),
        role=UserRole.PATIENT,
        is_active=True,
    )
    db.add(p_user)
    db.flush()

    patient = Patient(
        clinic_id=1,
        user_id=p_user.id,
        first_name="Fatma",
        last_name="Test",
        phone="05001112233",
        email="test_pat_workspace@baldental.com",
    )
    db.add(patient)
    db.flush()

    from datetime import datetime, timezone, timedelta
    start_dt = datetime.now(timezone.utc) + timedelta(days=1)
    end_dt = start_dt + timedelta(minutes=30)

    app_obj = Appointment(
        clinic_id=1,
        doctor_id=doctor.id,
        patient_id=patient.id,
        service_id=1,
        start_datetime=start_dt,
        end_datetime=end_dt,
        status=AppointmentStatus.CONFIRMED,
        notes="Test randevusu",
    )
    db.add(app_obj)
    db.commit()

    # Token
    token = erisim_tokeni_olustur({"sub": str(doc_user.id), "role": doc_user.role.value, "clinic_id": 1})
    headers = {"Authorization": f"Bearer {token}"}

    # 3. GET /api/v1/doctor/patients
    resp = client.get("/api/v1/doctor/patients", headers=headers)
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert "items" in data
    assert data["total"] >= 1
    patient_ids = [item["id"] for item in data["items"]]
    assert patient.id in patient_ids

    # 4. GET /api/v1/doctor/patients/{patient.id} Overview
    resp_overview = client.get(f"/api/v1/doctor/patients/{patient.id}", headers=headers)
    assert resp_overview.status_code == 200, resp_overview.text
    overview_data = resp_overview.json()
    assert overview_data["first_name"] == "Fatma"

    # 5. GET /api/v1/doctor/patients/{patient.id}/appointments Lazy Tab
    resp_apps = client.get(f"/api/v1/doctor/patients/{patient.id}/appointments", headers=headers)
    assert resp_apps.status_code == 200, resp_apps.text
    apps_data = resp_apps.json()
    assert len(apps_data) >= 1

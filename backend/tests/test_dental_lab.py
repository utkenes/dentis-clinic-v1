import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from datetime import datetime, date, timedelta, timezone

from app.models.user import User, UserRole
from app.models.doctor import Doctor
from app.models.patient import Patient
from app.models.dental_lab import DentalLab, LabJob, LabJobStatus, LabJobType
from app.core.security import sifre_hashle, erisim_tokeni_olustur


def test_dental_lab_crud_soft_deactivation_and_state_machine(client: TestClient, test_db: Session):
    db = test_db

    u_admin = User(clinic_id=1, email="lab_admin@baldental.com", password_hash=sifre_hashle("Pass123!"), role=UserRole.ADMIN, is_active=True)
    u_doc = User(clinic_id=1, email="lab_doc@baldental.com", password_hash=sifre_hashle("Pass123!"), role=UserRole.DOCTOR, is_active=True)
    u_pat = User(clinic_id=1, email="lab_pat@baldental.com", password_hash=sifre_hashle("Pass123!"), role=UserRole.PATIENT, is_active=True)
    db.add_all([u_admin, u_doc, u_pat])
    db.flush()

    doctor = Doctor(clinic_id=1, user_id=u_doc.id, first_name="Protez", last_name="Doktoru", specialty="Protez", is_active=True)
    patient = Patient(clinic_id=1, user_id=u_pat.id, first_name="Lab", last_name="Hastası", phone="05559990044", email=u_pat.email)
    db.add_all([doctor, patient])
    db.flush()

    from app.models.appointment import Appointment, AppointmentStatus
    app_link = Appointment(
        clinic_id=1,
        doctor_id=doctor.id,
        patient_id=patient.id,
        service_id=1,
        start_datetime=datetime.now(timezone.utc) + timedelta(days=1),
        end_datetime=datetime.now(timezone.utc) + timedelta(days=1, minutes=30),
        status=AppointmentStatus.CONFIRMED,
    )
    db.add(app_link)
    db.commit()

    token_admin = erisim_tokeni_olustur({"sub": str(u_admin.id), "role": u_admin.role.value, "clinic_id": 1})
    headers_admin = {"Authorization": f"Bearer {token_admin}"}

    token_doc = erisim_tokeni_olustur({"sub": str(u_doc.id), "role": u_doc.role.value, "clinic_id": 1})
    headers_doc = {"Authorization": f"Bearer {token_doc}"}

    # 1. Admin creates DentalLab
    resp_lab = client.post("/api/v1/admin/labs", json={
        "name": "Test Dental Protez Lab",
        "contact_name": "Ahmet Usta",
        "phone": "02125550000"
    }, headers=headers_admin)
    assert resp_lab.status_code == 201
    lab_id = resp_lab.json()["id"]

    # 2. Admin soft-deactivates DentalLab (is_active: false)
    resp_deact = client.patch(f"/api/v1/admin/labs/{lab_id}", json={"is_active": False}, headers=headers_admin)
    assert resp_deact.status_code == 200
    assert resp_deact.json()["is_active"] is False

    # Re-activate for test
    client.patch(f"/api/v1/admin/labs/{lab_id}", json={"is_active": True}, headers=headers_admin)

    # 3. Doctor creates DRAFT LabJob
    past_return_date = (date.today() - timedelta(days=2)).isoformat()
    resp_job = client.post("/api/v1/doctor/lab-jobs", json={
        "patient_id": patient.id,
        "lab_id": lab_id,
        "job_type": "CROWN",
        "tooth_numbers": "21",
        "material": "Zirconia",
        "shade": "A1",
        "notes": "Ön estetik kron",
        "expected_return_date": past_return_date,
    }, headers=headers_doc)
    assert resp_job.status_code == 201
    job_data = resp_job.json()
    job_id = job_data["id"]
    assert job_data["status"] == "DRAFT"

    # 4. Doctor updates DRAFT LabJob
    resp_update = client.patch(f"/api/v1/doctor/lab-jobs/{job_id}", json={
        "shade": "B1",
        "notes": "Güncellenmiş renk B1"
    }, headers=headers_doc)
    assert resp_update.status_code == 200
    assert resp_update.json()["shade"] == "B1"

    # 5. Invalid transition test: DRAFT -> DELIVERED (400 Bad Request)
    resp_inv = client.patch(f"/api/v1/doctor/lab-jobs/{job_id}/status", json={"status": "DELIVERED"}, headers=headers_doc)
    assert resp_inv.status_code == 400

    # 6. Valid transition chain: DRAFT -> READY_TO_SEND -> SENT_TO_LAB
    client.patch(f"/api/v1/doctor/lab-jobs/{job_id}/status", json={"status": "READY_TO_SEND"}, headers=headers_doc)
    resp_sent = client.patch(f"/api/v1/doctor/lab-jobs/{job_id}/status", json={"status": "SENT_TO_LAB"}, headers=headers_doc)
    assert resp_sent.status_code == 200
    assert resp_sent.json()["status"] == "SENT_TO_LAB"

    # 7. Derived property check: SENT_TO_LAB with past expected_return_date yields is_overdue == True
    assert resp_sent.json()["is_overdue"] is True
    assert resp_sent.json()["patient_status_text"] == "Laboratuvarda hazırlanıyor"

    # 8. Complete transition chain to DELIVERED
    client.patch(f"/api/v1/doctor/lab-jobs/{job_id}/status", json={"status": "RETURNED_TO_CLINIC"}, headers=headers_doc)
    client.patch(f"/api/v1/doctor/lab-jobs/{job_id}/status", json={"status": "QUALITY_CHECK"}, headers=headers_doc)
    
    # Test Rework transition: QUALITY_CHECK -> REWORK_REQUIRED -> SENT_TO_LAB
    resp_rework = client.patch(f"/api/v1/doctor/lab-jobs/{job_id}/status", json={"status": "REWORK_REQUIRED"}, headers=headers_doc)
    assert resp_rework.status_code == 200
    client.patch(f"/api/v1/doctor/lab-jobs/{job_id}/status", json={"status": "SENT_TO_LAB"}, headers=headers_doc)
    client.patch(f"/api/v1/doctor/lab-jobs/{job_id}/status", json={"status": "RETURNED_TO_CLINIC"}, headers=headers_doc)
    client.patch(f"/api/v1/doctor/lab-jobs/{job_id}/status", json={"status": "QUALITY_CHECK"}, headers=headers_doc)
    client.patch(f"/api/v1/doctor/lab-jobs/{job_id}/status", json={"status": "READY_FOR_PATIENT"}, headers=headers_doc)
    
    resp_deliv = client.patch(f"/api/v1/doctor/lab-jobs/{job_id}/status", json={"status": "DELIVERED"}, headers=headers_doc)
    assert resp_deliv.status_code == 200
    assert resp_deliv.json()["status"] == "DELIVERED"
    assert resp_deliv.json()["is_overdue"] is False
    assert resp_deliv.json()["patient_status_text"] == "Tamamlandı"

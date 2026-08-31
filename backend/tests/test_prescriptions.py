import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from datetime import datetime, timezone, timedelta

from app.models.user import User, UserRole
from app.models.doctor import Doctor
from app.models.patient import Patient
from app.models.appointment import Appointment
from app.models.prescription import Prescription, PrescriptionStatus
from app.core.security import sifre_hashle, erisim_tokeni_olustur


def test_prescription_lifecycle_and_immutability(client: TestClient, test_db: Session):
    db = test_db

    # Setup Doctor and Patient
    u_doc = User(clinic_id=1, email="rx_doc@baldental.com", password_hash=sifre_hashle("Pass123!"), role=UserRole.DOCTOR, is_active=True)
    u_pat = User(clinic_id=1, email="rx_pat@baldental.com", password_hash=sifre_hashle("Pass123!"), role=UserRole.PATIENT, is_active=True)
    u_staff = User(clinic_id=1, email="rx_staff@baldental.com", password_hash=sifre_hashle("Pass123!"), role=UserRole.STAFF, is_active=True)
    db.add_all([u_doc, u_pat, u_staff])
    db.flush()

    doctor = Doctor(clinic_id=1, user_id=u_doc.id, first_name="Reçete", last_name="Doktoru", specialty="Genel", is_active=True)
    patient = Patient(clinic_id=1, user_id=u_pat.id, first_name="Reçete", last_name="Hastası", phone="05559990011", email=u_pat.email)
    db.add_all([doctor, patient])
    db.flush()

    app_link = Appointment(
        clinic_id=1,
        doctor_id=doctor.id,
        patient_id=patient.id,
        service_id=1,
        start_datetime=datetime.now(timezone.utc) + timedelta(days=1),
        end_datetime=datetime.now(timezone.utc) + timedelta(days=1, minutes=30),
        status="CONFIRMED",
    )
    db.add(app_link)
    db.commit()

    token_doc = erisim_tokeni_olustur({"sub": str(u_doc.id), "role": u_doc.role.value, "clinic_id": 1})
    headers_doc = {"Authorization": f"Bearer {token_doc}"}

    token_pat = erisim_tokeni_olustur({"sub": str(u_pat.id), "role": u_pat.role.value, "clinic_id": 1})
    headers_pat = {"Authorization": f"Bearer {token_pat}"}

    token_staff = erisim_tokeni_olustur({"sub": str(u_staff.id), "role": u_staff.role.value, "clinic_id": 1})
    headers_staff = {"Authorization": f"Bearer {token_staff}"}

    # 1. Staff cannot create prescription (403 Forbidden)
    resp_staff_create = client.post(f"/api/v1/doctor/patients/{patient.id}/prescriptions", json={
        "notes": "Test staff notes",
        "items": [{"medication_name": "Test Med", "dosage": "500mg", "frequency": "1x daily", "duration": "3 days"}]
    }, headers=headers_staff)
    assert resp_staff_create.status_code == 403

    # 2. Doctor creates DRAFT prescription
    resp_create = client.post(f"/api/v1/doctor/patients/{patient.id}/prescriptions", json={
        "notes": "Doktor reçete notu",
        "items": [
            {"medication_name": "Paracetamol 500mg", "dosage": "500 mg", "route": "oral", "frequency": "2x daily", "duration": "5 days", "instructions": "Tok karnına"},
            {"medication_name": "Amoxicillin 1000mg", "dosage": "1000 mg", "route": "oral", "frequency": "2x daily", "duration": "7 days", "instructions": "Yemek sonrası"}
        ]
    }, headers=headers_doc)
    assert resp_create.status_code == 201, resp_create.text
    rx_data = resp_create.json()
    rx_id = rx_data["id"]
    assert rx_data["status"] == "DRAFT"
    assert len(rx_data["items"]) == 2

    # 3. Patient CANNOT see DRAFT prescription
    resp_pat_draft = client.get("/api/v1/patient/prescriptions", headers=headers_pat)
    assert resp_pat_draft.status_code == 200
    assert len(resp_pat_draft.json()) == 0

    # 4. Doctor updates DRAFT prescription
    resp_update = client.patch(f"/api/v1/doctor/prescriptions/{rx_id}", json={
        "notes": "Güncellenmiş doktor notu",
        "items": [{"medication_name": "Paracetamol 500mg", "dosage": "500 mg", "frequency": "3x daily", "duration": "3 days"}]
    }, headers=headers_doc)
    assert resp_update.status_code == 200
    assert len(resp_update.json()["items"]) == 1

    # 5. Doctor issues prescription (ISSUED)
    resp_issue = client.patch(f"/api/v1/doctor/prescriptions/{rx_id}/issue", headers=headers_doc)
    assert resp_issue.status_code == 200
    assert resp_issue.json()["status"] == "ISSUED"

    # 6. Immutability check: Attempting to edit ISSUED prescription returns 409 Conflict
    resp_edit_issued = client.patch(f"/api/v1/doctor/prescriptions/{rx_id}", json={"notes": "Değiştirme denemesi"}, headers=headers_doc)
    assert resp_edit_issued.status_code == 409

    # 7. Patient CAN now see ISSUED prescription
    resp_pat_issued = client.get("/api/v1/patient/prescriptions", headers=headers_pat)
    assert resp_pat_issued.status_code == 200
    pat_rxs = resp_pat_issued.json()
    assert len(pat_rxs) == 1
    assert pat_rxs[0]["id"] == rx_id
    assert pat_rxs[0]["status"] == "ISSUED"


def test_prescription_cross_clinic_isolation(client: TestClient, test_db: Session):
    db = test_db

    # Clinic 1 Doctor and Clinic 2 Patient
    u_doc = User(clinic_id=1, email="rx_c1_doc@baldental.com", password_hash=sifre_hashle("Pass123!"), role=UserRole.DOCTOR, is_active=True)
    u_pat2 = User(clinic_id=2, email="rx_c2_pat@baldental.com", password_hash=sifre_hashle("Pass123!"), role=UserRole.PATIENT, is_active=True)
    db.add_all([u_doc, u_pat2])
    db.flush()

    doctor = Doctor(clinic_id=1, user_id=u_doc.id, first_name="Klinik1", last_name="Doktor", specialty="Genel", is_active=True)
    patient2 = Patient(clinic_id=2, user_id=u_pat2.id, first_name="Klinik2", last_name="Hasta", phone="05559990022", email=u_pat2.email)
    db.add_all([doctor, patient2])
    db.commit()

    token_doc = erisim_tokeni_olustur({"sub": str(u_doc.id), "role": u_doc.role.value, "clinic_id": 1})
    headers_doc = {"Authorization": f"Bearer {token_doc}"}

    # Cross-clinic create denied (403 Forbidden)
    resp = client.post(f"/api/v1/doctor/patients/{patient2.id}/prescriptions", json={
        "items": [{"medication_name": "Test Med", "dosage": "500mg", "frequency": "1x daily", "duration": "3 days"}]
    }, headers=headers_doc)
    assert resp.status_code in (403, 404), resp.text

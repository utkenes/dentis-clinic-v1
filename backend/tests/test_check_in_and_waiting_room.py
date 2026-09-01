import pytest
from datetime import datetime, timezone, timedelta
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from app.models.user import User, UserRole
from app.models.doctor import Doctor
from app.models.patient import Patient
from app.models.service import Service
from app.models.appointment import Appointment, AppointmentStatus
from app.core.security import sifre_hashle, erisim_tokeni_olustur


def test_check_in_and_waiting_room_workflow(client: TestClient, test_db: Session):
    db = test_db

    # Seed entities
    u_staff = User(clinic_id=1, email="cw_staff@baldental.com", password_hash=sifre_hashle("Pass123!"), role=UserRole.STAFF, is_active=True)
    u_pat = User(clinic_id=1, email="cw_pat@baldental.com", password_hash=sifre_hashle("Pass123!"), role=UserRole.PATIENT, is_active=True)
    u_doc = User(clinic_id=1, email="cw_doc@baldental.com", password_hash=sifre_hashle("Pass123!"), role=UserRole.DOCTOR, is_active=True)
    db.add_all([u_staff, u_pat, u_doc])
    db.flush()

    doctor = Doctor(clinic_id=1, user_id=u_doc.id, first_name="CheckIn", last_name="Doktoru", specialty="Genel", is_active=True)
    patient = Patient(clinic_id=1, user_id=u_pat.id, first_name="CheckIn", last_name="Hastası", phone="05559990066", email=u_pat.email)
    service = Service(clinic_id=1, name="Muayene CW", duration_minutes=30, is_active=True)
    db.add_all([doctor, patient, service])
    db.flush()

    now = datetime.now(timezone.utc)
    app = Appointment(
        clinic_id=1,
        patient_id=patient.id,
        doctor_id=doctor.id,
        service_id=service.id,
        start_datetime=now,
        end_datetime=now + timedelta(minutes=30),
        status=AppointmentStatus.CONFIRMED,
    )
    db.add(app)
    db.commit()

    headers_staff = {"Authorization": f"Bearer {erisim_tokeni_olustur({'sub': str(u_staff.id), 'role': u_staff.role.value, 'clinic_id': 1})}"}
    headers_pat = {"Authorization": f"Bearer {erisim_tokeni_olustur({'sub': str(u_pat.id), 'role': u_pat.role.value, 'clinic_id': 1})}"}

    # 1. Staff Check-In
    resp = client.post(
        f"/api/v1/admin/appointments/{app.id}/check-in",
        headers=headers_staff,
        json={"arrival_note": "Hasta gişeye geldi"}
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ARRIVED"
    assert data["arrived_at"] is not None
    assert data["arrival_note"] == "Hasta gişeye geldi"

    # 2. Invalid Check-In transition rejected when COMPLETED
    app.status = AppointmentStatus.COMPLETED
    db.commit()

    resp_bad = client.post(
        f"/api/v1/admin/appointments/{app.id}/check-in",
        headers=headers_staff,
        json={}
    )
    assert resp_bad.status_code == 400

    # 3. Move ARRIVED patient to WAITING
    app.status = AppointmentStatus.ARRIVED
    app.arrived_at = now
    db.commit()

    resp_wait = client.patch(
        f"/api/v1/admin/appointments/{app.id}/waiting",
        headers=headers_staff,
        json={"arrival_note": "Beklemeye alındı"}
    )
    assert resp_wait.status_code == 200
    assert resp_wait.json()["status"] == "WAITING"
    assert resp_wait.json()["waiting_started_at"] is not None

    # 4. Patient role cannot check in
    resp_pat = client.post(
        f"/api/v1/admin/appointments/{app.id}/check-in",
        headers=headers_pat,
        json={}
    )
    assert resp_pat.status_code == 403

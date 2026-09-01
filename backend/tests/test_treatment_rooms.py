import pytest
from datetime import datetime, timezone, timedelta
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from app.models.user import User, UserRole
from app.models.doctor import Doctor
from app.models.patient import Patient
from app.models.service import Service
from app.models.treatment_room import TreatmentRoom
from app.models.appointment import Appointment, AppointmentStatus
from app.core.security import sifre_hashle, erisim_tokeni_olustur


def test_admin_treatment_room_crud_and_overlap(client: TestClient, test_db: Session):
    db = test_db

    u_admin = User(clinic_id=1, email="tr_admin@baldental.com", password_hash=sifre_hashle("Pass123!"), role=UserRole.ADMIN, is_active=True)
    u_staff = User(clinic_id=1, email="tr_staff@baldental.com", password_hash=sifre_hashle("Pass123!"), role=UserRole.STAFF, is_active=True)
    u_doc = User(clinic_id=1, email="tr_doc@baldental.com", password_hash=sifre_hashle("Pass123!"), role=UserRole.DOCTOR, is_active=True)
    u_pat = User(clinic_id=1, email="tr_pat@baldental.com", password_hash=sifre_hashle("Pass123!"), role=UserRole.PATIENT, is_active=True)
    db.add_all([u_admin, u_staff, u_doc, u_pat])
    db.flush()

    doctor = Doctor(clinic_id=1, user_id=u_doc.id, first_name="Room", last_name="Doktoru", specialty="Genel", is_active=True)
    patient = Patient(clinic_id=1, user_id=u_pat.id, first_name="Room", last_name="Hastası", phone="05559990077", email=u_pat.email)
    service = Service(clinic_id=1, name="Koltuk Muayene", duration_minutes=30, is_active=True)
    db.add_all([doctor, patient, service])
    db.flush()

    headers_admin = {"Authorization": f"Bearer {erisim_tokeni_olustur({'sub': str(u_admin.id), 'role': u_admin.role.value, 'clinic_id': 1})}"}
    headers_staff = {"Authorization": f"Bearer {erisim_tokeni_olustur({'sub': str(u_staff.id), 'role': u_staff.role.value, 'clinic_id': 1})}"}

    # 1. Create Room
    resp = client.post(
        "/api/v1/admin/treatment-rooms",
        headers=headers_admin,
        json={"name": "Koltuk X", "code": "KX-01", "room_type": "POLICLINIC", "notes": "Test koltuk"}
    )
    assert resp.status_code == 201
    room_id = resp.json()["id"]

    # 2. List Rooms
    resp_list = client.get("/api/v1/admin/treatment-rooms", headers=headers_staff)
    assert resp_list.status_code == 200
    assert any(r["id"] == room_id for r in resp_list.json())

    # 3. Soft Deactivate & Reactivate Room
    client.patch(f"/api/v1/admin/treatment-rooms/{room_id}", headers=headers_admin, json={"is_active": False})
    client.patch(f"/api/v1/admin/treatment-rooms/{room_id}", headers=headers_admin, json={"is_active": True})

    # 4. Scheduled overlap prevention
    now = datetime.now(timezone.utc)
    app1 = Appointment(
        clinic_id=1,
        patient_id=patient.id,
        doctor_id=doctor.id,
        service_id=service.id,
        start_datetime=now + timedelta(hours=2),
        end_datetime=now + timedelta(hours=3),
        status=AppointmentStatus.CONFIRMED,
        treatment_room_id=room_id,
    )
    app2 = Appointment(
        clinic_id=1,
        patient_id=patient.id,
        doctor_id=doctor.id,
        service_id=service.id,
        start_datetime=now + timedelta(hours=2, minutes=15),
        end_datetime=now + timedelta(hours=3, minutes=15),
        status=AppointmentStatus.CONFIRMED,
    )
    db.add_all([app1, app2])
    db.commit()

    resp_ov = client.patch(
        f"/api/v1/admin/appointments/{app2.id}/room",
        headers=headers_staff,
        json={"treatment_room_id": room_id}
    )
    assert resp_ov.status_code == 409
    assert "doludur" in resp_ov.json()["detail"]


def test_live_active_occupancy_prevention(client: TestClient, test_db: Session):
    db = test_db

    u_staff = User(clinic_id=1, email="tr2_staff@baldental.com", password_hash=sifre_hashle("Pass123!"), role=UserRole.STAFF, is_active=True)
    u_doc = User(clinic_id=1, email="tr2_doc@baldental.com", password_hash=sifre_hashle("Pass123!"), role=UserRole.DOCTOR, is_active=True)
    u_pat = User(clinic_id=1, email="tr2_pat@baldental.com", password_hash=sifre_hashle("Pass123!"), role=UserRole.PATIENT, is_active=True)
    db.add_all([u_staff, u_doc, u_pat])
    db.flush()

    doctor = Doctor(clinic_id=1, user_id=u_doc.id, first_name="Room2", last_name="Doktoru", specialty="Genel", is_active=True)
    patient = Patient(clinic_id=1, user_id=u_pat.id, first_name="Room2", last_name="Hastası", phone="05559990088", email=u_pat.email)
    service = Service(clinic_id=1, name="Muayene 2", duration_minutes=30, is_active=True)
    room = TreatmentRoom(clinic_id=1, name="Test Koltuk Live 2", is_active=True)
    db.add_all([doctor, patient, service, room])
    db.flush()

    now = datetime.now(timezone.utc)
    app1 = Appointment(
        clinic_id=1,
        patient_id=patient.id,
        doctor_id=doctor.id,
        service_id=service.id,
        start_datetime=now - timedelta(minutes=30),
        end_datetime=now + timedelta(minutes=30),
        status=AppointmentStatus.IN_TREATMENT,
        treatment_room_id=room.id,
        treatment_started_at=now - timedelta(minutes=20),
    )
    app2 = Appointment(
        clinic_id=1,
        patient_id=patient.id,
        doctor_id=doctor.id,
        service_id=service.id,
        start_datetime=now + timedelta(hours=5),
        end_datetime=now + timedelta(hours=6),
        status=AppointmentStatus.WAITING,
    )
    db.add_all([app1, app2])
    db.commit()

    headers_staff = {"Authorization": f"Bearer {erisim_tokeni_olustur({'sub': str(u_staff.id), 'role': u_staff.role.value, 'clinic_id': 1})}"}

    resp = client.patch(
        f"/api/v1/admin/appointments/{app2.id}/room",
        headers=headers_staff,
        json={"treatment_room_id": room.id}
    )
    assert resp.status_code == 409
    assert "canlı olarak dolu" in resp.json()["detail"]

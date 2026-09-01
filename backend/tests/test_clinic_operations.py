import pytest
from datetime import datetime, timezone, timedelta
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from app.models.user import User, UserRole
from app.models.doctor import Doctor
from app.models.patient import Patient
from app.models.service import Service
from app.models.appointment import Appointment, AppointmentStatus
from app.models.audit_log import AuditLog
from app.core.security import sifre_hashle, erisim_tokeni_olustur


def test_operations_board_metrics_and_roles(client: TestClient, test_db: Session):
    db = test_db

    u_admin = User(clinic_id=1, email="ops_admin@baldental.com", password_hash=sifre_hashle("Pass123!"), role=UserRole.ADMIN, is_active=True)
    u_staff = User(clinic_id=1, email="ops_staff@baldental.com", password_hash=sifre_hashle("Pass123!"), role=UserRole.STAFF, is_active=True)
    u_doc = User(clinic_id=1, email="ops_doc@baldental.com", password_hash=sifre_hashle("Pass123!"), role=UserRole.DOCTOR, is_active=True)
    u_pat = User(clinic_id=1, email="ops_pat@baldental.com", password_hash=sifre_hashle("Pass123!"), role=UserRole.PATIENT, is_active=True)
    db.add_all([u_admin, u_staff, u_doc, u_pat])
    db.flush()

    doctor = Doctor(clinic_id=1, user_id=u_doc.id, first_name="Ops", last_name="Doktoru", specialty="Genel", is_active=True)
    patient = Patient(clinic_id=1, user_id=u_pat.id, first_name="Ops", last_name="Hastası", phone="05559990012", email=u_pat.email)
    service = Service(clinic_id=1, name="Ops Muayene", duration_minutes=30, is_active=True)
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
    headers_admin = {"Authorization": f"Bearer {erisim_tokeni_olustur({'sub': str(u_admin.id), 'role': u_admin.role.value, 'clinic_id': 1})}"}

    # STAFF role access
    resp = client.get("/api/v1/admin/operations/today", headers=headers_staff)
    assert resp.status_code == 200
    data = resp.json()
    assert "summary" in data
    assert data["summary"]["total_today"] >= 1

    # ADMIN role access
    resp_admin = client.get("/api/v1/admin/operations/today", headers=headers_admin)
    assert resp_admin.status_code == 200


def test_mark_no_show_and_cancellation_metadata(client: TestClient, test_db: Session):
    db = test_db

    u_staff = User(clinic_id=1, email="ops2_staff@baldental.com", password_hash=sifre_hashle("Pass123!"), role=UserRole.STAFF, is_active=True)
    u_doc = User(clinic_id=1, email="ops2_doc@baldental.com", password_hash=sifre_hashle("Pass123!"), role=UserRole.DOCTOR, is_active=True)
    u_pat = User(clinic_id=1, email="ops2_pat@baldental.com", password_hash=sifre_hashle("Pass123!"), role=UserRole.PATIENT, is_active=True)
    db.add_all([u_staff, u_doc, u_pat])
    db.flush()

    doctor = Doctor(clinic_id=1, user_id=u_doc.id, first_name="Ops2", last_name="Doktoru", specialty="Genel", is_active=True)
    patient = Patient(clinic_id=1, user_id=u_pat.id, first_name="Ops2", last_name="Hastası", phone="05559990013", email=u_pat.email)
    service = Service(clinic_id=1, name="Ops2 Muayene", duration_minutes=30, is_active=True)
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

    # 1. Mark No Show
    resp = client.patch(
        f"/api/v1/admin/appointments/{app.id}/no-show",
        headers=headers_staff,
        json={"arrival_note": "Hasta telefonlara cevap vermedi"}
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "NO_SHOW"
    assert data["no_show_at"] is not None
    assert data["no_show_note"] == "Hasta telefonlara cevap vermedi"

    # Verify Audit Log
    logs = db.query(AuditLog).filter(
        AuditLog.entity_id == app.id,
        AuditLog.action == "APPOINTMENT_NO_SHOW"
    ).all()
    assert len(logs) >= 1

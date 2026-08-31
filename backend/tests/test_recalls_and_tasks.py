import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from datetime import datetime, date, timezone, timedelta

from app.models.user import User, UserRole
from app.models.doctor import Doctor
from app.models.patient import Patient
from app.models.appointment import Appointment, AppointmentStatus
from app.models.recall_task import Recall, RecallStatus, ClinicalTask, TaskStatus
from app.core.security import sifre_hashle, erisim_tokeni_olustur


def test_recall_and_task_invariants_and_workflow(client: TestClient, test_db: Session):
    db = test_db

    u_admin = User(clinic_id=1, email="rt_admin@baldental.com", password_hash=sifre_hashle("Pass123!"), role=UserRole.ADMIN, is_active=True)
    u_staff = User(clinic_id=1, email="rt_staff@baldental.com", password_hash=sifre_hashle("Pass123!"), role=UserRole.STAFF, is_active=True)
    u_doc = User(clinic_id=1, email="rt_doc@baldental.com", password_hash=sifre_hashle("Pass123!"), role=UserRole.DOCTOR, is_active=True)
    u_pat = User(clinic_id=1, email="rt_pat@baldental.com", password_hash=sifre_hashle("Pass123!"), role=UserRole.PATIENT, is_active=True)
    db.add_all([u_admin, u_staff, u_doc, u_pat])
    db.flush()

    doctor = Doctor(clinic_id=1, user_id=u_doc.id, first_name="Takip", last_name="Doktoru", specialty="Genel", is_active=True)
    patient = Patient(clinic_id=1, user_id=u_pat.id, first_name="Takip", last_name="Hastası", phone="05559990055", email=u_pat.email)
    db.add_all([doctor, patient])
    db.flush()

    start_dt = datetime.now(timezone.utc) + timedelta(days=3)
    appointment = Appointment(
        clinic_id=1,
        doctor_id=doctor.id,
        patient_id=patient.id,
        service_id=1,
        start_datetime=start_dt,
        end_datetime=start_dt + timedelta(minutes=30),
        status=AppointmentStatus.CONFIRMED,
    )
    db.add(appointment)
    db.commit()

    token_doc = erisim_tokeni_olustur({"sub": str(u_doc.id), "role": u_doc.role.value, "clinic_id": 1})
    headers_doc = {"Authorization": f"Bearer {token_doc}"}

    token_admin = erisim_tokeni_olustur({"sub": str(u_admin.id), "role": u_admin.role.value, "clinic_id": 1})
    headers_admin = {"Authorization": f"Bearer {token_admin}"}

    # 1. Doctor creates Recall
    due_d = (date.today() + timedelta(days=7)).isoformat()
    resp_rec = client.post(f"/api/v1/doctor/patients/{patient.id}/recalls", json={
        "patient_id": patient.id,
        "recall_type": "ROUTINE_CHECKUP",
        "due_date": due_d,
        "notes": "6 aylık diş hekimi kontrolü"
    }, headers=headers_doc)
    assert resp_rec.status_code == 201
    rec_id = resp_rec.json()["id"]

    # 2. Invariant Test: Transition to SCHEDULED without appointment_id FAILS (400 Bad Request)
    resp_sched_fail = client.patch(f"/api/v1/admin/recalls/{rec_id}/status", json={
        "status": "SCHEDULED"
    }, headers=headers_admin)
    assert resp_sched_fail.status_code == 400
    assert "randevu bağlantısı" in resp_sched_fail.json()["detail"]

    # 3. Valid transition to SCHEDULED with appointment_id SUCCEEDS
    resp_sched_ok = client.patch(f"/api/v1/admin/recalls/{rec_id}/status", json={
        "status": "SCHEDULED",
        "appointment_id": appointment.id
    }, headers=headers_admin)
    assert resp_sched_ok.status_code == 200
    assert resp_sched_ok.json()["status"] == "SCHEDULED"
    assert resp_sched_ok.json()["appointment_id"] == appointment.id

    # 4. Invariant Test: Assigning task to PATIENT role user FAILS (400 Bad Request)
    resp_task_pat_fail = client.post("/api/v1/admin/tasks", json={
        "patient_id": patient.id,
        "assigned_user_id": u_pat.id,  # PATIENT user!
        "title": "Geçersiz Atama"
    }, headers=headers_admin)
    assert resp_task_pat_fail.status_code == 400
    assert "PATIENT" in resp_task_pat_fail.json()["detail"]

    # 5. Valid ClinicalTask creation and completion
    resp_task_ok = client.post("/api/v1/admin/tasks", json={
        "patient_id": patient.id,
        "assigned_user_id": u_staff.id,  # STAFF user!
        "title": "Hastayı Kontrol İçin Ara",
        "description": "Randevu teyidi alınacak."
    }, headers=headers_admin)
    assert resp_task_ok.status_code == 201
    task_id = resp_task_ok.json()["id"]

    resp_task_comp = client.patch(f"/api/v1/admin/tasks/{task_id}/status", json={
        "status": "COMPLETED"
    }, headers=headers_admin)
    assert resp_task_comp.status_code == 200
    assert resp_task_comp.json()["status"] == "COMPLETED"

    # 6. Timeline verification: Doctor gets Phase 14 timeline events
    resp_timeline = client.get(f"/api/v1/doctor/patients/{patient.id}/timeline", headers=headers_doc)
    assert resp_timeline.status_code == 200
    events = resp_timeline.json()
    assert any(e["event_type"] == "RECALL" for e in events)
    assert any(e["event_type"] == "CLINICAL_TASK" for e in events)

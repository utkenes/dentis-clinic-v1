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


def test_doctor_chairside_workflow(client: TestClient, test_db: Session):
    db = test_db

    u_doc = User(clinic_id=1, email="dc_doc@baldental.com", password_hash=sifre_hashle("Pass123!"), role=UserRole.DOCTOR, is_active=True)
    u_pat = User(clinic_id=1, email="dc_pat@baldental.com", password_hash=sifre_hashle("Pass123!"), role=UserRole.PATIENT, is_active=True)
    db.add_all([u_doc, u_pat])
    db.flush()

    doctor = Doctor(clinic_id=1, user_id=u_doc.id, first_name="Koltuğumdaki", last_name="Doktor", specialty="Genel", is_active=True)
    patient = Patient(clinic_id=1, user_id=u_pat.id, first_name="Koltuğumdaki", last_name="Hasta", phone="05559990099", email=u_pat.email)
    service = Service(clinic_id=1, name="Koltuk Muayenesi", duration_minutes=30, is_active=True)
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
        status=AppointmentStatus.WAITING,
        waiting_started_at=now - timedelta(minutes=10),
    )
    db.add(app)
    db.commit()

    headers_doc = {"Authorization": f"Bearer {erisim_tokeni_olustur({'sub': str(u_doc.id), 'role': u_doc.role.value, 'clinic_id': 1})}"}

    # 1. Get Doctor Today
    resp = client.get("/api/v1/doctor/today", headers=headers_doc)
    assert resp.status_code == 200
    data = resp.json()
    assert any(p["id"] == app.id for p in data["waiting_patients"])

    # 2. Start Treatment (WAITING -> IN_TREATMENT)
    resp_start = client.patch(
        f"/api/v1/doctor/appointments/{app.id}/start-treatment",
        headers=headers_doc
    )
    assert resp_start.status_code == 200
    assert resp_start.json()["status"] == "IN_TREATMENT"
    assert resp_start.json()["treatment_started_at"] is not None

    # 3. Complete Treatment (IN_TREATMENT -> COMPLETED)
    resp_comp = client.patch(
        f"/api/v1/doctor/appointments/{app.id}/complete",
        headers=headers_doc
    )
    assert resp_comp.status_code == 200
    assert resp_comp.json()["status"] == "COMPLETED"
    assert resp_comp.json()["completed_at"] is not None


def test_doctor_shortcut_start_treatment_from_arrived(client: TestClient, test_db: Session):
    db = test_db

    u_doc = User(clinic_id=1, email="dc2_doc@baldental.com", password_hash=sifre_hashle("Pass123!"), role=UserRole.DOCTOR, is_active=True)
    u_pat = User(clinic_id=1, email="dc2_pat@baldental.com", password_hash=sifre_hashle("Pass123!"), role=UserRole.PATIENT, is_active=True)
    db.add_all([u_doc, u_pat])
    db.flush()

    doctor = Doctor(clinic_id=1, user_id=u_doc.id, first_name="Kısayol", last_name="Doktoru", specialty="Genel", is_active=True)
    patient = Patient(clinic_id=1, user_id=u_pat.id, first_name="Kısayol", last_name="Hastası", phone="05559990010", email=u_pat.email)
    service = Service(clinic_id=1, name="Hızlı Muayene", duration_minutes=30, is_active=True)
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
        status=AppointmentStatus.ARRIVED,
        arrived_at=now - timedelta(minutes=5),
    )
    db.add(app)
    db.commit()

    headers_doc = {"Authorization": f"Bearer {erisim_tokeni_olustur({'sub': str(u_doc.id), 'role': u_doc.role.value, 'clinic_id': 1})}"}

    # Direct shortcut transition ARRIVED -> IN_TREATMENT
    resp = client.patch(
        f"/api/v1/doctor/appointments/{app.id}/start-treatment",
        headers=headers_doc
    )
    assert resp.status_code == 200
    assert resp.json()["status"] == "IN_TREATMENT"


def test_doctor_cannot_operate_on_other_doctors_appointment(client: TestClient, test_db: Session):
    db = test_db

    u_doc = User(clinic_id=1, email="dc3_doc@baldental.com", password_hash=sifre_hashle("Pass123!"), role=UserRole.DOCTOR, is_active=True)
    u_pat = User(clinic_id=1, email="dc3_pat@baldental.com", password_hash=sifre_hashle("Pass123!"), role=UserRole.PATIENT, is_active=True)
    db.add_all([u_doc, u_pat])
    db.flush()

    doctor = Doctor(clinic_id=1, user_id=u_doc.id, first_name="Yetkisiz", last_name="Doktor", specialty="Genel", is_active=True)
    patient = Patient(clinic_id=1, user_id=u_pat.id, first_name="Yetkisiz", last_name="Hasta", phone="05559990011", email=u_pat.email)
    service = Service(clinic_id=1, name="Muayene 3", duration_minutes=30, is_active=True)
    db.add_all([doctor, patient, service])
    db.flush()

    # Appointment for doctor_id = 9999 (not demo_doctor)
    now = datetime.now(timezone.utc)
    app = Appointment(
        clinic_id=1,
        patient_id=patient.id,
        doctor_id=9999,
        service_id=service.id,
        start_datetime=now,
        end_datetime=now + timedelta(minutes=30),
        status=AppointmentStatus.WAITING,
    )
    db.add(app)
    db.commit()

    headers_doc = {"Authorization": f"Bearer {erisim_tokeni_olustur({'sub': str(u_doc.id), 'role': u_doc.role.value, 'clinic_id': 1})}"}

    resp = client.patch(
        f"/api/v1/doctor/appointments/{app.id}/start-treatment",
        headers=headers_doc
    )
    assert resp.status_code == 404


def test_doctor_full_authority_odontogram_and_inventory(client: TestClient, test_db: Session):
    db = test_db

    u_doc = User(clinic_id=1, email="full_doc@baldental.com", password_hash=sifre_hashle("Pass123!"), role=UserRole.DOCTOR, is_active=True)
    u_pat = User(clinic_id=1, email="full_pat@baldental.com", password_hash=sifre_hashle("Pass123!"), role=UserRole.PATIENT, is_active=True)
    db.add_all([u_doc, u_pat])
    db.flush()

    doctor = Doctor(clinic_id=1, user_id=u_doc.id, first_name="TamYetki", last_name="Doktoru", specialty="Genel", is_active=True)
    patient = Patient(clinic_id=1, user_id=u_pat.id, first_name="TamYetki", last_name="Hastası", phone="05559990099", email=u_pat.email)
    db.add_all([doctor, patient])
    db.flush()

    from app.models.inventory import InventoryItem, InventoryCategory, InventoryUnit
    inv_item = InventoryItem(clinic_id=1, name="Operasyon Kompoziti", sku="COMP-100", category=InventoryCategory.COMPOSITE, current_stock=50, unit=InventoryUnit.BOX, is_active=True)


    db.add(inv_item)
    db.commit()

    headers_doc = {"Authorization": f"Bearer {erisim_tokeni_olustur({'sub': str(u_doc.id), 'role': u_doc.role.value, 'clinic_id': 1})}"}

    # 1. Doctor adds Tooth Finding (Odontogram)
    resp_finding = client.post(
        f"/api/v1/admin/patients/{patient.id}/odontogram/findings",
        json={
            "tooth_number": 16,
            "finding_type": "caries",
            "notes": "Derin çürük gözlemlendi",

        },
        headers=headers_doc,
    )
    assert resp_finding.status_code == 201
    finding_data = resp_finding.json()
    assert finding_data["tooth_number"] == 16
    assert finding_data["finding_type"] == "caries"


    # 2. Doctor queries Inventory Items
    resp_items = client.get("/api/v1/admin/inventory/items", headers=headers_doc)
    assert resp_items.status_code == 200
    assert any(it["id"] == inv_item.id for it in resp_items.json())

    # 3. Doctor performs Stock Adjustment (Material Usage / Stock Out)
    resp_stock = client.post(
        f"/api/v1/admin/inventory/items/{inv_item.id}/adjust",
        json={
            "quantity": 2,
            "direction": "OUT",
            "reason": "Tedavide 2 kutu kompozit kullanıldı",
        },
        headers=headers_doc,
    )
    assert resp_stock.status_code == 200
    assert resp_stock.json()["quantity"] == 2


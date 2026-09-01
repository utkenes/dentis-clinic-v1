import pytest
from datetime import date, datetime, timedelta, timezone
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.clinic import Clinic
from app.models.user import User, UserRole
from app.models.doctor import Doctor
from app.models.patient import Patient
from app.models.service import Service
from app.models.appointment import Appointment, AppointmentStatus
from app.models.audit_log import AuditLog
from app.core.security import sifre_hashle, erisim_tokeni_olustur


@pytest.fixture
def setup_phase16_env(test_db: Session):
    db = test_db
    clinic = Clinic(name="Phase 16 Test Clinic", slug="phase16-clinic", registration_code="P16-TEST-CODE")
    db.add(clinic)
    db.flush()

    u_admin = User(clinic_id=clinic.id, email="p16_admin@test.com", password_hash=sifre_hashle("Pass123!"), role=UserRole.ADMIN, is_active=True)
    u_staff = User(clinic_id=clinic.id, email="p16_staff@test.com", password_hash=sifre_hashle("Pass123!"), role=UserRole.STAFF, is_active=True)
    u_doc = User(clinic_id=clinic.id, email="p16_doc@test.com", password_hash=sifre_hashle("Pass123!"), role=UserRole.DOCTOR, is_active=True)
    u_pat = User(clinic_id=clinic.id, email="p16_pat@test.com", password_hash=sifre_hashle("Pass123!"), role=UserRole.PATIENT, is_active=True)
    db.add_all([u_admin, u_staff, u_doc, u_pat])
    db.flush()

    doctor = Doctor(clinic_id=clinic.id, user_id=u_doc.id, first_name="Inv", last_name="Doktoru", specialty="Genel", is_active=True)
    patient = Patient(clinic_id=clinic.id, user_id=u_pat.id, first_name="Inv", last_name="Hastası", phone="05551112233", email=u_pat.email)
    service = Service(clinic_id=clinic.id, name="Test İşlem", duration_minutes=30, is_active=True)
    db.add_all([doctor, patient, service])
    db.flush()

    now = datetime.now(timezone.utc)
    appointment = Appointment(
        clinic_id=clinic.id,
        patient_id=patient.id,
        doctor_id=doctor.id,
        service_id=service.id,
        start_datetime=now,
        end_datetime=now + timedelta(minutes=30),
        status=AppointmentStatus.CONFIRMED,
    )
    db.add(appointment)
    db.commit()

    headers_admin = {"Authorization": f"Bearer {erisim_tokeni_olustur({'sub': str(u_admin.id), 'role': u_admin.role.value, 'clinic_id': clinic.id})}"}
    headers_staff = {"Authorization": f"Bearer {erisim_tokeni_olustur({'sub': str(u_staff.id), 'role': u_staff.role.value, 'clinic_id': clinic.id})}"}
    headers_doctor = {"Authorization": f"Bearer {erisim_tokeni_olustur({'sub': str(u_doc.id), 'role': u_doc.role.value, 'clinic_id': clinic.id})}"}
    headers_patient = {"Authorization": f"Bearer {erisim_tokeni_olustur({'sub': str(u_pat.id), 'role': u_pat.role.value, 'clinic_id': clinic.id})}"}

    return {
        "clinic": clinic,
        "admin": u_admin,
        "staff": u_staff,
        "doctor_user": u_doc,
        "doctor": doctor,
        "patient": patient,
        "appointment": appointment,
        "headers_admin": headers_admin,
        "headers_staff": headers_staff,
        "headers_doctor": headers_doctor,
        "headers_patient": headers_patient,
    }


def test_admin_catalog_crud_and_isolation(client: TestClient, test_db: Session, setup_phase16_env):
    env = setup_phase16_env
    # 1. Admin creates item
    payload = {
        "name": "Test Kompozit A2",
        "sku": "TEST-COMP-A2",
        "category": "COMPOSITE",
        "unit": "SYRINGE",
        "minimum_stock_level": 5.0,
        "tracks_lot": True,
        "tracks_expiration": True,
    }
    response = client.post("/api/v1/admin/inventory/items", json=payload, headers=env["headers_admin"])
    assert response.status_code == 201
    data = response.json()
    item_id = data["id"]
    assert data["name"] == "Test Kompozit A2"

    # 2. Staff visibility
    resp_staff = client.get("/api/v1/admin/inventory/items", headers=env["headers_staff"])
    assert resp_staff.status_code == 200
    items = resp_staff.json()
    assert any(i["id"] == item_id for i in items)

    # 3. Patient denied
    resp_pat = client.get("/api/v1/admin/inventory/items", headers=env["headers_patient"])
    assert resp_pat.status_code == 403

    # 4. Soft deactivate
    resp_deact = client.patch(f"/api/v1/admin/inventory/items/{item_id}", json={"is_active": False}, headers=env["headers_admin"])
    assert resp_deact.status_code == 200
    assert resp_deact.json()["is_active"] is False


def test_expiration_tracked_lot_requires_expiration_date(client: TestClient, test_db: Session, setup_phase16_env):
    env = setup_phase16_env
    payload_item = {
        "name": "Son Kullanma Takip Edilen Solüsyon",
        "category": "ANESTHETIC",
        "unit": "BOTTLE",
        "tracks_expiration": True,
    }
    res_item = client.post("/api/v1/admin/inventory/items", json=payload_item, headers=env["headers_admin"])
    item_id = res_item.json()["id"]

    # Attempt lot creation without expiration_date -> 400
    payload_lot_invalid = {
        "inventory_item_id": item_id,
        "lot_number": "LOT-NO-EXP",
    }
    res_lot_inv = client.post("/api/v1/admin/inventory/lots", json=payload_lot_invalid, headers=env["headers_admin"])
    assert res_lot_inv.status_code == 400
    assert "son kullanma tarihi" in res_lot_inv.json()["detail"].lower()


    # Valid lot -> 201
    payload_lot_valid = {
        "inventory_item_id": item_id,
        "lot_number": "LOT-WITH-EXP",
        "expiration_date": str(date.today() + timedelta(days=90)),
        "initial_stock": 10.0,
    }
    res_lot_val = client.post("/api/v1/admin/inventory/lots", json=payload_lot_valid, headers=env["headers_admin"])
    assert res_lot_val.status_code == 201


def test_lot_tracked_item_cannot_be_consumed_without_lot_id(client: TestClient, test_db: Session, setup_phase16_env):
    env = setup_phase16_env
    res_item = client.post(
        "/api/v1/admin/inventory/items",
        json={"name": "Lot Takipli Cerrahi Sütür", "category": "SURGICAL", "unit": "BOX", "tracks_lot": True},
        headers=env["headers_admin"],
    )
    item_id = res_item.json()["id"]
    client.post(f"/api/v1/admin/inventory/items/{item_id}/stock-in", json={"quantity": 20.0}, headers=env["headers_admin"])

    usage_payload = {
        "patient_id": env["patient"].id,
        "inventory_item_id": item_id,
        "quantity": 2.0,
    }
    res_usage = client.post(f"/api/v1/doctor/appointments/{env['appointment'].id}/material-usage", json=usage_payload, headers=env["headers_doctor"])
    assert res_usage.status_code == 400
    assert "lot takiplidir" in res_usage.json()["detail"].lower() or "lot seçimi zorunludur" in res_usage.json()["detail"].lower()


def test_total_stock_sufficient_but_selected_lot_insufficient_returns_409(client: TestClient, test_db: Session, setup_phase16_env):
    env = setup_phase16_env
    res_item = client.post(
        "/api/v1/admin/inventory/items",
        json={"name": "Kompozit B1", "category": "COMPOSITE", "unit": "SYRINGE", "tracks_lot": True, "tracks_expiration": True},
        headers=env["headers_admin"],
    )
    item_id = res_item.json()["id"]

    res_lot_a = client.post(
        "/api/v1/admin/inventory/lots",
        json={"inventory_item_id": item_id, "lot_number": "LOT-A", "expiration_date": str(date.today() + timedelta(days=60)), "initial_stock": 2.0},
        headers=env["headers_admin"],
    )
    lot_a_id = res_lot_a.json()["id"]

    client.post(
        "/api/v1/admin/inventory/lots",
        json={"inventory_item_id": item_id, "lot_number": "LOT-B", "expiration_date": str(date.today() + timedelta(days=120)), "initial_stock": 10.0},
        headers=env["headers_admin"],
    )

    usage_payload = {
        "patient_id": env["patient"].id,
        "inventory_item_id": item_id,
        "lot_id": lot_a_id,
        "quantity": 5.0,
    }
    res_usage = client.post(f"/api/v1/doctor/appointments/{env['appointment'].id}/material-usage", json=usage_payload, headers=env["headers_doctor"])
    assert res_usage.status_code == 409
    assert "lot stoğu yetersiz" in res_usage.json()["detail"].lower()


def test_expired_lot_disposal_flow(client: TestClient, test_db: Session, setup_phase16_env):
    env = setup_phase16_env
    res_item = client.post(
        "/api/v1/admin/inventory/items",
        json={"name": "Son Kullanması Geçmiş Materyal", "category": "OTHER", "unit": "PIECE", "tracks_expiration": True},
        headers=env["headers_admin"],
    )
    item_id = res_item.json()["id"]

    res_lot = client.post(
        "/api/v1/admin/inventory/lots",
        json={"inventory_item_id": item_id, "lot_number": "LOT-OLD", "expiration_date": str(date.today() - timedelta(days=5)), "initial_stock": 15.0},
        headers=env["headers_admin"],
    )
    lot_id = res_lot.json()["id"]

    res_disp = client.post(f"/api/v1/admin/inventory/lots/{lot_id}/dispose", headers=env["headers_admin"])
    assert res_disp.status_code == 200
    assert res_disp.json()["movement_type"] == "EXPIRED"

    res_item_refreshed = client.get(f"/api/v1/admin/inventory/items/{item_id}", headers=env["headers_admin"])
    item_data = res_item_refreshed.json()
    assert item_data["current_stock"] == 0.0
    lot_data = next(l for l in item_data["lots"] if l["id"] == lot_id)
    assert lot_data["current_stock"] == 0.0
    assert lot_data["is_active"] is False


def test_running_sterilization_cycle_cannot_accept_or_remove_items(client: TestClient, test_db: Session, setup_phase16_env):
    env = setup_phase16_env
    res_s1 = client.post("/api/v1/admin/instrument-sets", json={"name": "Set 1", "code": "SET-01"}, headers=env["headers_admin"])
    s1_id = res_s1.json()["id"]
    res_s2 = client.post("/api/v1/admin/instrument-sets", json={"name": "Set 2", "code": "SET-02"}, headers=env["headers_admin"])
    s2_id = res_s2.json()["id"]

    res_cyc = client.post("/api/v1/admin/sterilization/cycles", json={"cycle_code": "CYC-RUN-TEST", "instrument_set_ids": [s1_id]}, headers=env["headers_admin"])
    cyc_id = res_cyc.json()["id"]

    res_start = client.patch(f"/api/v1/admin/sterilization/cycles/{cyc_id}/start", headers=env["headers_admin"])
    assert res_start.status_code == 200
    assert res_start.json()["status"] == "RUNNING"

    res_add = client.post(f"/api/v1/admin/sterilization/cycles/{cyc_id}/items/{s2_id}", headers=env["headers_admin"])
    assert res_add.status_code == 409

    res_del = client.delete(f"/api/v1/admin/sterilization/cycles/{cyc_id}/items/{s1_id}", headers=env["headers_admin"])
    assert res_del.status_code == 409


def test_failed_sterilization_cycle_returns_contained_sets_to_awaiting_sterilization(client: TestClient, test_db: Session, setup_phase16_env):
    env = setup_phase16_env
    res_s = client.post("/api/v1/admin/instrument-sets", json={"name": "Kanal Seti", "code": "KANAL-01"}, headers=env["headers_admin"])
    s_id = res_s.json()["id"]

    res_cyc = client.post("/api/v1/admin/sterilization/cycles", json={"cycle_code": "CYC-FAIL-TEST", "instrument_set_ids": [s_id]}, headers=env["headers_admin"])
    cyc_id = res_cyc.json()["id"]
    client.patch(f"/api/v1/admin/sterilization/cycles/{cyc_id}/start", headers=env["headers_admin"])

    res_fail = client.patch(f"/api/v1/admin/sterilization/cycles/{cyc_id}/fail", headers=env["headers_admin"])
    assert res_fail.status_code == 200
    assert res_fail.json()["status"] == "FAILED"

    res_set_check = client.get(f"/api/v1/admin/instrument-sets/{s_id}", headers=env["headers_admin"])
    assert res_set_check.json()["status"] == "AWAITING_STERILIZATION"


def test_appointment_completion_closes_active_instrument_usage_and_marks_set_used_dirty(client: TestClient, test_db: Session, setup_phase16_env):
    env = setup_phase16_env
    res_s = client.post("/api/v1/admin/instrument-sets", json={"name": "Steril Çene Seti", "code": "CENE-01"}, headers=env["headers_admin"])
    s_id = res_s.json()["id"]
    client.patch(f"/api/v1/admin/instrument-sets/{s_id}", json={"status": "STERILE_READY"}, headers=env["headers_admin"])

    assign_payload = {
        "instrument_set_id": s_id,
        "patient_id": env["patient"].id,
        "appointment_id": env["appointment"].id,
    }
    res_assign = client.post(f"/api/v1/doctor/appointments/{env['appointment'].id}/instrument-set", json=assign_payload, headers=env["headers_doctor"])
    assert res_assign.status_code == 201

    res_set_in_use = client.get(f"/api/v1/admin/instrument-sets/{s_id}", headers=env["headers_admin"])
    assert res_set_in_use.json()["status"] == "IN_USE"

    client.patch(f"/api/v1/doctor/appointments/{env['appointment'].id}/start", headers=env["headers_doctor"])
    res_comp = client.patch(f"/api/v1/doctor/appointments/{env['appointment'].id}/complete", headers=env["headers_doctor"])
    assert res_comp.status_code == 200


    res_set_dirty = client.get(f"/api/v1/admin/instrument-sets/{s_id}", headers=env["headers_admin"])
    assert res_set_dirty.json()["status"] == "USED_DIRTY"


def test_audit_logs_recorded_for_critical_mutations(client: TestClient, test_db: Session, setup_phase16_env):
    env = setup_phase16_env
    res_item = client.post("/api/v1/admin/inventory/items", json={"name": "Denetimli Materyal", "category": "OTHER"}, headers=env["headers_admin"])
    item_id = res_item.json()["id"]

    audit = test_db.query(AuditLog).filter(AuditLog.entity_type == "InventoryItem", AuditLog.entity_id == item_id).first()
    assert audit is not None
    assert audit.action == "INVENTORY_ITEM_CREATED"

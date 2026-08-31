"""
Phase 13.3 - Doktor Portalı Stabilizasyon ve Hata Düzeltme Unit Testleri.
"""

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from datetime import datetime, timezone, timedelta

from app.models.user import User, UserRole
from app.models.doctor import Doctor
from app.models.patient import Patient
from app.models.appointment import Appointment, AppointmentStatus
from app.models.service import Service
from app.core.security import sifre_hashle, erisim_tokeni_olustur


def test_doctor_services_endpoint(client: TestClient, test_db: Session):
    db = test_db

    # Doktor ve Hizmet
    doc_user = User(
        clinic_id=1,
        email="test_doc_services@baldental.com",
        password_hash=sifre_hashle("Pass123!"),
        role=UserRole.DOCTOR,
        is_active=True,
    )
    db.add(doc_user)
    db.flush()

    doctor = Doctor(
        clinic_id=1,
        user_id=doc_user.id,
        first_name="Orhan",
        last_name="Hizmet",
        specialty="Ortodonti",
        is_active=True,
    )
    db.add(doctor)
    db.flush()

    service = Service(
        clinic_id=1,
        name="Tel Tedavisi Muayene",
        duration_minutes=30,
        is_active=True,
    )
    db.add(service)
    db.commit()

    token = erisim_tokeni_olustur({"sub": str(doc_user.id), "role": doc_user.role.value, "clinic_id": 1})
    headers = {"Authorization": f"Bearer {token}"}

    # GET /api/v1/doctor/services
    resp = client.get("/api/v1/doctor/services", headers=headers)
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert isinstance(data, list)
    assert len(data) >= 1
    assert any(s["name"] == "Tel Tedavisi Muayene" for s in data)


def test_doctor_strict_patient_authorization(client: TestClient, test_db: Session):
    db = test_db

    # Doktor
    doc_user = User(
        clinic_id=1,
        email="test_doc_auth@baldental.com",
        password_hash=sifre_hashle("Pass123!"),
        role=UserRole.DOCTOR,
        is_active=True,
    )
    db.add(doc_user)
    db.flush()

    doctor = Doctor(
        clinic_id=1,
        user_id=doc_user.id,
        first_name="Can",
        last_name="Yetki",
        specialty="Genel",
        is_active=True,
    )
    db.add(doctor)
    db.flush()

    # Hasta 1: Aynı klinikte ama doktor ile HİÇBİR İLİŞKİSİ YOK
    p_user1 = User(
        clinic_id=1,
        email="unlinked_patient@baldental.com",
        password_hash=sifre_hashle("Pass123!"),
        role=UserRole.PATIENT,
        is_active=True,
    )
    db.add(p_user1)
    db.flush()
    patient_unlinked = Patient(
        clinic_id=1,
        user_id=p_user1.id,
        first_name="İlişkisiz",
        last_name="Hasta",
        phone="05550000000",
        email=p_user1.email,
    )
    db.add(patient_unlinked)
    db.flush()

    # Hasta 2: Bu doktor ile randevusu var
    p_user2 = User(
        clinic_id=1,
        email="linked_patient@baldental.com",
        password_hash=sifre_hashle("Pass123!"),
        role=UserRole.PATIENT,
        is_active=True,
    )
    db.add(p_user2)
    db.flush()
    patient_linked = Patient(
        clinic_id=1,
        user_id=p_user2.id,
        first_name="İlişkili",
        last_name="Hasta",
        phone="05551111111",
        email=p_user2.email,
    )
    db.add(patient_linked)
    db.flush()

    start_dt = datetime.now(timezone.utc) + timedelta(days=2)
    app = Appointment(
        clinic_id=1,
        doctor_id=doctor.id,
        patient_id=patient_linked.id,
        service_id=1,
        start_datetime=start_dt,
        end_datetime=start_dt + timedelta(minutes=30),
        status=AppointmentStatus.CONFIRMED,
    )
    db.add(app)
    db.commit()

    token = erisim_tokeni_olustur({"sub": str(doc_user.id), "role": doc_user.role.value, "clinic_id": 1})
    headers = {"Authorization": f"Bearer {token}"}

    # 1. İlişkisiz hastanın detayına erişim DENIED (403 Forbidden)
    resp_unlinked = client.get(f"/api/v1/doctor/patients/{patient_unlinked.id}", headers=headers)
    assert resp_unlinked.status_code == 403, "Aynı klinikte olsa bile ilişkisiz hastaya erişim engellenmelidir"

    # 2. İlişkili hastanın detayına erişim OK (200 OK)
    resp_linked = client.get(f"/api/v1/doctor/patients/{patient_linked.id}", headers=headers)
    assert resp_linked.status_code == 200, resp_linked.text
    assert resp_linked.json()["first_name"] == "İlişkili"


def test_doctor_schedule_serialization(client: TestClient, test_db: Session):
    db = test_db

    doc_user = User(
        clinic_id=1,
        email="test_doc_sched@baldental.com",
        password_hash=sifre_hashle("Pass123!"),
        role=UserRole.DOCTOR,
        is_active=True,
    )
    db.add(doc_user)
    db.flush()

    doctor = Doctor(
        clinic_id=1,
        user_id=doc_user.id,
        first_name="Hakan",
        last_name="Takvim",
        specialty="Periodontoloji",
        is_active=True,
    )
    db.add(doctor)
    db.commit()

    token = erisim_tokeni_olustur({"sub": str(doc_user.id), "role": doc_user.role.value, "clinic_id": 1})
    headers = {"Authorization": f"Bearer {token}"}

    resp = client.get("/api/v1/doctor/schedule", headers=headers)
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert "working_periods" in data
    assert "appointments" in data
    assert "approved_time_off" in data or "approved_time_offs" in data
    assert isinstance(data["working_periods"], list)
    assert isinstance(data["appointments"], list)


def test_doctor_profile_patch_semantics(client: TestClient, test_db: Session):
    db = test_db

    doc_user = User(
        clinic_id=1,
        email="test_doc_profile@baldental.com",
        password_hash=sifre_hashle("Pass123!"),
        role=UserRole.DOCTOR,
        is_active=True,
    )
    db.add(doc_user)
    db.flush()

    doctor = Doctor(
        clinic_id=1,
        user_id=doc_user.id,
        first_name="Sibel",
        last_name="Profil",
        specialty="Pedodonti",
        bio="Eski biyo",
        is_active=True,
    )
    db.add(doctor)
    db.commit()

    token = erisim_tokeni_olustur({"sub": str(doc_user.id), "role": doc_user.role.value, "clinic_id": 1})
    headers = {"Authorization": f"Bearer {token}"}

    # PATCH bio
    resp = client.patch("/api/v1/doctor/profile", json={"bio": "Yeni güncellenmiş biyografi"}, headers=headers)
    assert resp.status_code == 200, resp.text
    assert resp.json()["bio"] == "Yeni güncellenmiş biyografi"


def test_doctor_appointment_detail_contract_and_statuses(client: TestClient, test_db: Session):
    db = test_db

    # Doctor 1 & Doctor 2
    u1 = User(clinic_id=1, email="doc_detail1@baldental.com", password_hash=sifre_hashle("Pass123!"), role=UserRole.DOCTOR, is_active=True)
    u2 = User(clinic_id=1, email="doc_detail2@baldental.com", password_hash=sifre_hashle("Pass123!"), role=UserRole.DOCTOR, is_active=True)
    pu = User(clinic_id=1, email="patient_detail1@baldental.com", password_hash=sifre_hashle("Pass123!"), role=UserRole.PATIENT, is_active=True)
    db.add_all([u1, u2, pu])
    db.flush()

    doc1 = Doctor(clinic_id=1, user_id=u1.id, first_name="Aylin", last_name="Detay", specialty="Genel", is_active=True)
    doc2 = Doctor(clinic_id=1, user_id=u2.id, first_name="Bora", last_name="Detay", specialty="Genel", is_active=True)
    patient = Patient(clinic_id=1, user_id=pu.id, first_name="Cem", last_name="Hasta", phone="05559998877", email=pu.email)
    service = Service(clinic_id=1, name="Muayene Test", duration_minutes=30, is_active=True)
    db.add_all([doc1, doc2, patient, service])
    db.flush()

    now = datetime.now(timezone.utc)
    statuses = [AppointmentStatus.CONFIRMED, AppointmentStatus.COMPLETED, AppointmentStatus.CANCELLED, AppointmentStatus.NO_SHOW]
    app_ids = []

    for idx, st in enumerate(statuses):
        start_dt = now + timedelta(days=idx + 1)
        app = Appointment(
            clinic_id=1,
            doctor_id=doc1.id,
            patient_id=patient.id,
            service_id=service.id,
            start_datetime=start_dt,
            end_datetime=start_dt + timedelta(minutes=30),
            status=st,
        )
        db.add(app)
        db.flush()
        app_ids.append(app.id)

    db.commit()

    token1 = erisim_tokeni_olustur({"sub": str(u1.id), "role": u1.role.value, "clinic_id": 1})
    headers1 = {"Authorization": f"Bearer {token1}"}

    token2 = erisim_tokeni_olustur({"sub": str(u2.id), "role": u2.role.value, "clinic_id": 1})
    headers2 = {"Authorization": f"Bearer {token2}"}

    # Verify all statuses return 200 OK and populated relations
    for app_id in app_ids:
        resp = client.get(f"/api/v1/doctor/appointments/{app_id}", headers=headers1)
        assert resp.status_code == 200, resp.text
        data = resp.json()
        assert data["id"] == app_id
        assert data["doctor"] is not None
        assert data["doctor"]["first_name"] == "Aylin"
        assert data["service"] is not None
        assert data["service"]["name"] == "Muayene Test"
        assert data["patient"] is not None
        assert data["patient"]["first_name"] == "Cem"

    # Cross-doctor access denied (Doctor 2 trying to view Doctor 1's appointment)
    resp_cross = client.get(f"/api/v1/doctor/appointments/{app_ids[0]}", headers=headers2)
    assert resp_cross.status_code in (403, 404), "Başka doktora ait randevuya erişim engellenmelidir"


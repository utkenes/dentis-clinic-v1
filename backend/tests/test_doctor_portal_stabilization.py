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

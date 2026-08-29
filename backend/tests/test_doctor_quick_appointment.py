"""
Phase 13.1 — Registration Hardening, Admin Account Provisioning & Doctor Quick Appointment Tests.
"""

from datetime import date, time, timedelta
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.clinic import Clinic
from app.models.user import User, UserRole
from app.models.doctor import Doctor
from app.models.patient import Patient
from app.models.service import Service
from app.models.schedule import DoctorSchedule, DoctorTimeOff
from app.models.appointment import Appointment, AppointmentStatus
from app.models.patient_intake import IntakeStatus
from app.core.security import erisim_tokeni_olustur, sifre_hashle


@pytest.fixture
def test_setup(test_db: Session):
    """
    Klinik 1, Admin 1, Staff 1, Doctor 1 (hesaplı), Doctor 2 (hesapsız), Patient 1, Service 1 oluşturur.
    Klinik 2 (diğer tenant) oluşturur.
    """
    clinic1 = Clinic(name="Phase13.1 Dental Clinic", slug="p131-clinic", registration_code="P131-CLINIC", is_active=True)
    clinic2 = Clinic(name="Other Tenant Clinic", slug="other-clinic", registration_code="OTHER-CLINIC", is_active=True)
    test_db.add_all([clinic1, clinic2])
    test_db.flush()

    # Admin User
    admin_user = User(
        clinic_id=clinic1.id,
        email="admin_p131@clinic.com",
        password_hash=sifre_hashle("AdminPass123!"),
        role=UserRole.ADMIN,
        is_active=True,
    )

    # Staff User
    staff_user = User(
        clinic_id=clinic1.id,
        email="staff_p131@clinic.com",
        password_hash=sifre_hashle("StaffPass123!"),
        role=UserRole.STAFF,
        is_active=True,
    )

    # Doctor 1 User & Doctor Profile
    doctor1_user = User(
        clinic_id=clinic1.id,
        email="dr.ahmet@clinic.com",
        password_hash=sifre_hashle("DoctorPass123!"),
        role=UserRole.DOCTOR,
        is_active=True,
    )
    test_db.add_all([admin_user, staff_user, doctor1_user])
    test_db.flush()

    doctor1 = Doctor(
        clinic_id=clinic1.id,
        user_id=doctor1_user.id,
        first_name="Ahmet",
        last_name="Yılmaz",
        specialty="Ortodonti",
        is_active=True,
    )
    test_db.add(doctor1)
    test_db.flush()

    # Doctor 1 Schedule (Monday-Friday 09:00-17:00)
    for day in range(5):
        sch = DoctorSchedule(
            clinic_id=clinic1.id,
            doctor_id=doctor1.id,
            day_of_week=day,
            start_time=time(9, 0),
            end_time=time(17, 0),
            is_active=True,
        )
        test_db.add(sch)

    # Service 1
    service1 = Service(
        clinic_id=clinic1.id,
        name="Diş Muayenesi & Temizlik",
        duration_minutes=30,
        is_active=True,
    )
    test_db.add(service1)
    test_db.flush()
    doctor1.services.append(service1)

    # Patient 1 User & Profile in Clinic 1
    patient1_user = User(
        clinic_id=clinic1.id,
        email="zeynep@example.com",
        password_hash=sifre_hashle("PatientPass123!"),
        role=UserRole.PATIENT,
        is_active=True,
    )

    # Patient 2 User & Profile in Clinic 2
    patient_other_user = User(
        clinic_id=clinic2.id,
        email="other@example.com",
        password_hash=sifre_hashle("PatientPass123!"),
        role=UserRole.PATIENT,
        is_active=True,
    )
    test_db.add_all([patient1_user, patient_other_user])
    test_db.flush()

    patient1 = Patient(
        clinic_id=clinic1.id,
        user_id=patient1_user.id,
        first_name="Zeynep",
        last_name="Kaya",
        phone="05551112233",
        email="zeynep@example.com",
    )
    
    patient_other = Patient(
        clinic_id=clinic2.id,
        user_id=patient_other_user.id,
        first_name="Farklı",
        last_name="Klinik Hastası",
        phone="05559998877",
        email="other@example.com",
    )
    test_db.add_all([patient1, patient_other])
    test_db.commit()

    return {
        "clinic1": clinic1,
        "clinic2": clinic2,
        "admin_user": admin_user,
        "staff_user": staff_user,
        "doctor1_user": doctor1_user,
        "doctor1": doctor1,
        "service1": service1,
        "patient1": patient1,
        "patient_other": patient_other,
    }


def auth_headers(user: User) -> dict:
    token = erisim_tokeni_olustur({"sub": str(user.id), "role": user.role.value, "clinic_id": user.clinic_id})
    return {"Authorization": f"Bearer {token}"}


# ----------------------------------------------------
# 1. PUBLIC REGISTRATION HARDENING TESTS
# ----------------------------------------------------

def test_public_registration_creates_patient_only(client: TestClient, test_setup):
    """
    Halka açık kayıt her zaman PATIENT rolünde hasta kaydı oluşturur.
    """
    response = client.post(
        "/api/v1/auth/register",
        json={
            "first_name": "Deneme",
            "last_name": "Hasta",
            "email": "public_patient@example.com",
            "password": "Password123!",
            "phone": "05330000000",
        },
    )
    assert response.status_code == 201
    data = response.json()
    assert data["role"] == "PATIENT"
    assert data["email"] == "public_patient@example.com"


def test_public_registration_ignores_or_rejects_privileged_role(client: TestClient, test_setup):
    """
    İstemci 'role': 'DOCTOR' / 'ADMIN' göndermeye çalışsa bile şemada role alanı yok/yok sayılır, PATIENT açılır.
    """
    response = client.post(
        "/api/v1/auth/register",
        json={
            "first_name": "Hacker",
            "last_name": "Doctor",
            "email": "hacker_dr@example.com",
            "password": "Password123!",
            "role": "DOCTOR",
        },
    )
    assert response.status_code == 201
    data = response.json()
    assert data["role"] == "PATIENT"


# ----------------------------------------------------
# 2. ADMIN PRIVILEGED ACCOUNT PROVISIONING TESTS
# ----------------------------------------------------

def test_admin_can_create_doctor_account_dual_modes(client: TestClient, test_setup):
    """
    ADMIN, hem sadece profil (Mode A) hem de profil + giriş hesabı (Mode B) ile doktor oluşturabilir.
    """
    admin_headers = auth_headers(test_setup["admin_user"])

    # Mode A: Sadece profil
    res_a = client.post(
        "/api/v1/admin/doctors",
        headers=admin_headers,
        json={
            "first_name": "Mehmet",
            "last_name": "Öztürk",
            "specialty": "Pedodonti",
            "create_login_account": False,
        },
    )
    assert res_a.status_code == 201
    data_a = res_a.json()
    assert data_a["first_name"] == "Mehmet"

    # Mode B: Profil + Giriş hesabı
    res_b = client.post(
        "/api/v1/admin/doctors",
        headers=admin_headers,
        json={
            "first_name": "Ayşe",
            "last_name": "Çelik",
            "specialty": "Endodonti",
            "create_login_account": True,
            "email": "dr.ayse@clinic.com",
            "password": "DoctorPass123!",
        },
    )
    assert res_b.status_code == 201
    data_b = res_b.json()
    assert data_b["first_name"] == "Ayşe"


def test_non_admin_cannot_create_doctor_account(client: TestClient, test_setup):
    """
    Doktor veya Staff kullanıcısı doktor ekleyemez (403 Forbidden).
    """
    doctor_headers = auth_headers(test_setup["doctor1_user"])
    res = client.post(
        "/api/v1/admin/doctors",
        headers=doctor_headers,
        json={
            "first_name": "Unauthorized",
            "last_name": "Doctor",
            "specialty": "Genel",
        },
    )
    assert res.status_code == 403


def test_admin_can_create_staff_account(client: TestClient, test_setup):
    """
    ADMIN kullanıcısı STAFF hesabı tanımlayabilir.
    """
    admin_headers = auth_headers(test_setup["admin_user"])
    res = client.post(
        "/api/v1/admin/users/staff",
        headers=admin_headers,
        json={
            "first_name": "Fatma",
            "last_name": "Sekreter",
            "email": "staff_fatma@clinic.com",
            "password": "StaffPass123!",
        },
    )
    assert res.status_code == 201
    data = res.json()
    assert data["role"] == "STAFF"
    assert data["email"] == "staff_fatma@clinic.com"


# ----------------------------------------------------
# 3. DOCTOR QUICK APPOINTMENT TESTS
# ----------------------------------------------------

def test_doctor_patient_search(client: TestClient, test_setup):
    """
    Doktor kendi kliniğindeki hastaları arayabilir.
    """
    doc_headers = auth_headers(test_setup["doctor1_user"])
    res = client.get("/api/v1/doctor/patients/search?q=Zeynep", headers=doc_headers)
    assert res.status_code == 200, res.json()
    data = res.json()
    assert len(data) >= 1
    assert data[0]["first_name"] == "Zeynep"


def test_doctor_quick_create_patient(client: TestClient, test_setup):
    """
    Doktor hızlı hasta kaydı oluşturabilir.
    """
    doc_headers = auth_headers(test_setup["doctor1_user"])
    res = client.post(
        "/api/v1/doctor/patients/quick-create",
        headers=doc_headers,
        json={
            "first_name": "Can",
            "last_name": "Yılmaz",
            "phone": "05443332211",
            "email": "can@example.com",
        },
    )
    assert res.status_code == 201
    data = res.json()
    assert data["first_name"] == "Can"
    assert data["phone"] == "05443332211"


def test_doctor_quick_appointment_success(client: TestClient, test_setup):
    """
    Doktor kendi adına başarıyla hızlı randevu oluşturabilir.
    """
    doc_headers = auth_headers(test_setup["doctor1_user"])
    target_date_obj = date.today() + timedelta(days=1)
    while target_date_obj.weekday() >= 5:
        target_date_obj += timedelta(days=1)
    target_date = target_date_obj.strftime("%Y-%m-%d")

    res = client.post(
        "/api/v1/doctor/appointments",
        headers=doc_headers,
        json={
            "patient_id": test_setup["patient1"].id,
            "service_id": test_setup["service1"].id,
            "date": target_date,
            "start_time": "10:00",
            "notes": "Acil hasta başvurusu",
        },
    )
    assert res.status_code == 201
    data = res.json()
    assert data["doctor_id"] == test_setup["doctor1"].id
    assert data["patient_id"] == test_setup["patient1"].id
    assert data["intake_status"] == "NOT_STARTED"
    assert data["notes"] == "Acil hasta başvurusu"


def test_doctor_cannot_book_other_clinic_patient(client: TestClient, test_setup):
    """
    Doktor başka kliniğe ait bir hasta için randevu oluşturamaz (404/403).
    """
    doc_headers = auth_headers(test_setup["doctor1_user"])
    target_date_obj = date.today() + timedelta(days=1)
    while target_date_obj.weekday() >= 5:
        target_date_obj += timedelta(days=1)
    target_date = target_date_obj.strftime("%Y-%m-%d")

    res = client.post(
        "/api/v1/doctor/appointments",
        headers=doc_headers,
        json={
            "patient_id": test_setup["patient_other"].id,
            "service_id": test_setup["service1"].id,
            "date": target_date,
            "start_time": "11:00",
        },
    )
    assert res.status_code == 404

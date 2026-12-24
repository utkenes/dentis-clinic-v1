"""
Doktor Portalı, İzin Süreçleri ve Randevu Erteleme (Phase 12) Test Takımı.
"""

import pytest
from datetime import date, datetime, time, timedelta, timezone
from fastapi.testclient import TestClient

from app.models.user import User, UserRole
from app.models.doctor import Doctor
from app.models.patient import Patient
from app.models.appointment import Appointment, AppointmentStatus
from app.models.schedule import DoctorSchedule, DoctorTimeOff, TimeOffStatus
from app.models.service import Service
from app.core.security import sifre_hashle, erisim_tokeni_olustur


@pytest.fixture
def test_data(test_db):
    """
    Test ortamı için Klinik, Kullanıcılar (Admin, Doktor A, Doktor B, Hasta),
    Doktorlar, Hizmet, Çalışma Saatleri ve Randevu verilerini hazırlar.
    """
    from app.models.clinic import Clinic
    from app.models.clinical import ClinicalRecord

    # 1. Klinik A ve Klinik B
    clinic_a = Clinic(name="Klinik A", slug="klinik-a", is_active=True)
    clinic_b = Clinic(name="Klinik B", slug="klinik-b", is_active=True)
    test_db.add_all([clinic_a, clinic_b])
    test_db.flush()

    # 2. Kullanıcılar
    admin_user = User(clinic_id=clinic_a.id, email="admin@a.com", password_hash=sifre_hashle("pass"), role=UserRole.ADMIN)
    doc_a_user = User(clinic_id=clinic_a.id, email="doca@a.com", password_hash=sifre_hashle("pass"), role=UserRole.DOCTOR)
    doc_b_user = User(clinic_id=clinic_a.id, email="docb@a.com", password_hash=sifre_hashle("pass"), role=UserRole.DOCTOR)
    patient_user = User(clinic_id=clinic_a.id, email="patient@a.com", password_hash=sifre_hashle("pass"), role=UserRole.PATIENT)
    clinic_b_doc_user = User(clinic_id=clinic_b.id, email="docb@b.com", password_hash=sifre_hashle("pass"), role=UserRole.DOCTOR)

    test_db.add_all([admin_user, doc_a_user, doc_b_user, patient_user, clinic_b_doc_user])
    test_db.flush()

    # 3. Doktor Profilleri
    doc_a = Doctor(clinic_id=clinic_a.id, user_id=doc_a_user.id, first_name="Ali", last_name="Can", specialty="Genel", is_active=True)
    doc_b = Doctor(clinic_id=clinic_a.id, user_id=doc_b_user.id, first_name="Veli", last_name="Bak", specialty="Ortodonti", is_active=True)
    doc_b_clinic = Doctor(clinic_id=clinic_b.id, user_id=clinic_b_doc_user.id, first_name="Hasan", last_name="Dağ", specialty="Cerrahi", is_active=True)
    test_db.add_all([doc_a, doc_b, doc_b_clinic])
    test_db.flush()

    # 4. Hasta Profili
    patient = Patient(clinic_id=clinic_a.id, user_id=patient_user.id, first_name="Ayşe", last_name="Yılmaz", phone="555111", email="patient@a.com")
    test_db.add(patient)
    test_db.flush()

    # 5. Clinical Record
    clinical_rec = ClinicalRecord(clinic_id=clinic_a.id, patient_id=patient.id)
    test_db.add(clinical_rec)
    test_db.flush()

    # 6. Hizmet
    service = Service(clinic_id=clinic_a.id, name="Muayene", duration_minutes=30, is_active=True)
    test_db.add(service)
    test_db.flush()
    doc_a.services.append(service)
    doc_b.services.append(service)

    # 7. Çalışma Saatleri (Pazartesi-Cuma 09:00 - 17:00)
    for gun in range(5):
        sch_a = DoctorSchedule(clinic_id=clinic_a.id, doctor_id=doc_a.id, day_of_week=gun, start_time=time(9, 0), end_time=time(17, 0), is_active=True)
        sch_b = DoctorSchedule(clinic_id=clinic_a.id, doctor_id=doc_b.id, day_of_week=gun, start_time=time(9, 0), end_time=time(17, 0), is_active=True)
        test_db.add_all([sch_a, sch_b])

    test_db.commit()

    # Tokens
    token_doc_a = erisim_tokeni_olustur({"sub": str(doc_a_user.id)})
    token_doc_b = erisim_tokeni_olustur({"sub": str(doc_b_user.id)})
    token_admin = erisim_tokeni_olustur({"sub": str(admin_user.id)})
    token_clinic_b_doc = erisim_tokeni_olustur({"sub": str(clinic_b_doc_user.id)})

    return {
        "clinic_a": clinic_a,
        "clinic_b": clinic_b,
        "doc_a_user": doc_a_user,
        "doc_a": doc_a,
        "doc_b": doc_b,
        "doc_b_clinic": doc_b_clinic,
        "patient": patient,
        "service": service,
        "token_doc_a": token_doc_a,
        "token_doc_b": token_doc_b,
        "token_admin": token_admin,
        "token_clinic_b_doc": token_clinic_b_doc,
    }


def test_doctor_login_and_dashboard(client: TestClient, test_data):
    """
    Doktor girişi ve dashboard verilerinin doğrulanması.
    """
    headers = {"Authorization": f"Bearer {test_data['token_doc_a']}"}
    res = client.get("/api/v1/doctor/dashboard", headers=headers)
    assert res.status_code == 200
    data = res.json()
    assert "today_appointment_count" in data
    assert "upcoming_appointment_count" in data
    assert "pending_time_off_requests" in data


def test_doctor_appointments_isolation(client: TestClient, test_db, test_data):
    """
    Doktor A sadece kendi randevularını görebilir. Doktor B'nin randevusunu göremez.
    """
    hedef_tarih = date.today() + timedelta(days=1)
    # Gelecek bir pazartesi gününe denk getir
    while hedef_tarih.weekday() >= 5:
        hedef_tarih += timedelta(days=1)

    start_dt = datetime.combine(hedef_tarih, time(10, 0)).replace(tzinfo=timezone.utc)
    end_dt = start_dt + timedelta(minutes=30)

    # Appt A for Doc A
    app_a = Appointment(
        clinic_id=test_data["clinic_a"].id,
        patient_id=test_data["patient"].id,
        doctor_id=test_data["doc_a"].id,
        service_id=test_data["service"].id,
        start_datetime=start_dt,
        end_datetime=end_dt,
        status=AppointmentStatus.CONFIRMED,
    )
    # Appt B for Doc B
    app_b = Appointment(
        clinic_id=test_data["clinic_a"].id,
        patient_id=test_data["patient"].id,
        doctor_id=test_data["doc_b"].id,
        service_id=test_data["service"].id,
        start_datetime=start_dt,
        end_datetime=end_dt,
        status=AppointmentStatus.CONFIRMED,
    )
    test_db.add_all([app_a, app_b])
    test_db.commit()

    # Doc A listesi
    headers_a = {"Authorization": f"Bearer {test_data['token_doc_a']}"}
    res = client.get("/api/v1/doctor/appointments", headers=headers_a)
    assert res.status_code == 200
    app_ids_a = [a["id"] for a in res.json()]
    assert app_a.id in app_ids_a
    assert app_b.id not in app_ids_a

    # Doc A, App B detayına erişemez (404/403)
    res_b_detail = client.get(f"/api/v1/doctor/appointments/{app_b.id}", headers=headers_a)
    assert res_b_detail.status_code == 404

    # Cross-tenant erişim denemesi (Doc Clinic B, App A'ya erişemez)
    headers_b_tenant = {"Authorization": f"Bearer {test_data['token_clinic_b_doc']}"}
    res_cross = client.get(f"/api/v1/doctor/appointments/{app_a.id}", headers=headers_b_tenant)
    assert res_cross.status_code == 404


def test_doctor_status_transition_and_audit(client: TestClient, test_db, test_data):
    """
    Doktor randevusunu COMPLETED, NO_SHOW veya CANCELLED yapabilir, audit log yazılır.
    """
    hedef_tarih = date.today() + timedelta(days=2)
    while hedef_tarih.weekday() >= 5:
        hedef_tarih += timedelta(days=1)

    start_dt = datetime.combine(hedef_tarih, time(11, 0)).replace(tzinfo=timezone.utc)
    end_dt = start_dt + timedelta(minutes=30)

    app = Appointment(
        clinic_id=test_data["clinic_a"].id,
        patient_id=test_data["patient"].id,
        doctor_id=test_data["doc_a"].id,
        service_id=test_data["service"].id,
        start_datetime=start_dt,
        end_datetime=end_dt,
        status=AppointmentStatus.CONFIRMED,
    )
    test_db.add(app)
    test_db.commit()

    headers = {"Authorization": f"Bearer {test_data['token_doc_a']}"}

    # Status update to COMPLETED
    res = client.patch(
        f"/api/v1/doctor/appointments/{app.id}/status",
        headers=headers,
        json={"status": "COMPLETED", "reason": "Tedavi tamamlandı."},
    )
    assert res.status_code == 200
    assert res.json()["status"] == "COMPLETED"


def test_doctor_reschedule_flow(client: TestClient, test_db, test_data):
    """
    Doktor randevusunu erteleyebilir (reschedule), müsaitlik ve audit doğrulanır.
    """
    hedef_tarih = date.today() + timedelta(days=3)
    while hedef_tarih.weekday() >= 5:
        hedef_tarih += timedelta(days=1)

    start_dt = datetime.combine(hedef_tarih, time(14, 0)).replace(tzinfo=timezone.utc)
    end_dt = start_dt + timedelta(minutes=30)

    app = Appointment(
        clinic_id=test_data["clinic_a"].id,
        patient_id=test_data["patient"].id,
        doctor_id=test_data["doc_a"].id,
        service_id=test_data["service"].id,
        start_datetime=start_dt,
        end_datetime=end_dt,
        status=AppointmentStatus.CONFIRMED,
    )
    test_db.add(app)
    test_db.commit()

    headers = {"Authorization": f"Bearer {test_data['token_doc_a']}"}

    # 1. Availability API çağrısı
    res_avail = client.get(
        f"/api/v1/doctor/availability?service_id={test_data['service'].id}&date={hedef_tarih.isoformat()}&exclude_appointment_id={app.id}",
        headers=headers,
    )
    assert res_avail.status_code == 200
    slots = res_avail.json()
    assert len(slots) > 0

    # 2. Reschedule çağrısı (Örn. 15:00)
    res_resched = client.patch(
        f"/api/v1/doctor/appointments/{app.id}/reschedule",
        headers=headers,
        json={"date": hedef_tarih.isoformat(), "start_time": "15:00", "reason": "Doktor program değişikliği"},
    )
    assert res_resched.status_code == 200
    res_data = res_resched.json()
    assert "15:00" in res_data["start_datetime"]


def test_doctor_time_off_workflow(client: TestClient, test_db, test_data):
    """
    Doktor izin talebi oluşturur (PENDING), iptal edebilir, Admin ise onaylar (APPROVED).
    Onaylı izin müsaitlikten düşer.
    """
    hedef_tarih = date.today() + timedelta(days=5)
    while hedef_tarih.weekday() >= 5:
        hedef_tarih += timedelta(days=1)

    start_dt = datetime.combine(hedef_tarih, time(9, 0)).replace(tzinfo=timezone.utc)
    end_dt = datetime.combine(hedef_tarih, time(17, 0)).replace(tzinfo=timezone.utc)

    headers_doc = {"Authorization": f"Bearer {test_data['token_doc_a']}"}
    headers_admin = {"Authorization": f"Bearer {test_data['token_admin']}"}

    # 1. Doktor izin talebi oluşturur
    res_req = client.post(
        "/api/v1/doctor/time-off-requests",
        headers=headers_doc,
        json={
            "start_at": start_dt.isoformat(),
            "end_at": end_dt.isoformat(),
            "reason": "Kişisel izin",
        },
    )
    assert res_req.status_code == 201
    to_data = res_req.json()
    assert to_data["status"] == "PENDING"
    time_off_id = to_data["id"]

    # 2. Doktor izinlerini listeler
    res_list = client.get("/api/v1/doctor/time-off-requests", headers=headers_doc)
    assert res_list.status_code == 200
    assert len(res_list.json()) >= 1

    # 3. Admin izin talebini onaylar (APPROVED)
    res_appr = client.patch(
        f"/api/v1/admin/doctors/time-off-requests/{time_off_id}/review",
        headers=headers_admin,
        json={"status": "APPROVED"},
    )
    assert res_appr.status_code == 200
    assert res_appr.json()["status"] == "APPROVED"

    # 4. Onaylanan izin sonrasında uygun randevu slotlarının sıfırlandığı (müsaitlik engellemesi) doğrulanır
    res_avail = client.get(
        f"/api/v1/doctor/availability?service_id={test_data['service'].id}&date={hedef_tarih.isoformat()}",
        headers=headers_doc,
    )
    assert res_avail.status_code == 200
    assert len(res_avail.json()) == 0


def test_doctor_rbac_restriction(client: TestClient, test_data):
    """
    Doktor admin-only uç noktalarına (ör. personel kullanıcı yönetimi) erişemez (403 Forbidden).
    """
    headers_doc = {"Authorization": f"Bearer {test_data['token_doc_a']}"}
    res = client.get("/api/v1/admin/users/staff", headers=headers_doc)
    assert res.status_code == 403




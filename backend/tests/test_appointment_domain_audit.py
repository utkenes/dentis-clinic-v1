"""
Randevu Alanı (Appointment Domain) Veritabanı ve İş Kuralları Regresyon Testleri.
"""

from datetime import datetime, date, time, timedelta, timezone
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.clinic import Clinic
from app.models.user import User, UserRole
from app.models.patient import Patient
from app.models.doctor import Doctor
from app.models.service import Service
from app.models.schedule import DoctorSchedule
from app.core.security import sifre_hashle, erisim_tokeni_olustur
from app.services.clinic_service import validate_doctor_service_eligibility


@pytest.fixture
def audit_test_data(test_db: Session):
    """
    Test için izole klinik, admin, hasta, doktor ve hizmet verileri hazırlar.
    """
    # 1. Klinik
    klinik = Clinic(
        name="Audit Test Klinik",
        slug="audit-test-klinik",
        registration_code="DENTIS-AUDIT-2026",
        is_active=True,
    )
    test_db.add(klinik)
    test_db.flush()

    # 2. Admin Kullanıcı
    admin_user = User(
        clinic_id=klinik.id,
        email="audit_admin@klinik.com",
        password_hash=sifre_hashle("Sifre123!"),
        role=UserRole.ADMIN,
        is_active=True,
    )
    test_db.add(admin_user)

    # 3. Hasta Kullanıcı ve Profili
    hasta_user = User(
        clinic_id=klinik.id,
        email="audit_patient@klinik.com",
        password_hash=sifre_hashle("Sifre123!"),
        role=UserRole.PATIENT,
        is_active=True,
    )
    test_db.add(hasta_user)
    test_db.flush()

    hasta_profil = Patient(
        clinic_id=klinik.id,
        user_id=hasta_user.id,
        first_name="Test",
        last_name="Hasta",
        phone="+905550009988",
        email=hasta_user.email,
    )
    test_db.add(hasta_profil)

    # 4. Hizmet 1 ve Hizmet 2
    hizmet1 = Service(
        clinic_id=klinik.id,
        name="Genel Muayene",
        duration_minutes=30,
        is_active=True,
    )
    hizmet2 = Service(
        clinic_id=klinik.id,
        name="Kanal Tedavisi",
        duration_minutes=45,
        is_active=True,
    )
    test_db.add_all([hizmet1, hizmet2])
    test_db.flush()

    # 5. Farklı Klinik Hizmeti (Cross-Tenant testi için)
    farkli_klinik = Clinic(
        name="Farkli Klinik",
        slug="farkli-klinik",
        registration_code="DENTIS-DIFF-2026",
        is_active=True,
    )
    test_db.add(farkli_klinik)
    test_db.flush()

    farkli_hizmet = Service(
        clinic_id=farkli_klinik.id,
        name="Yabanci Hizmet",
        duration_minutes=30,
        is_active=True,
    )
    test_db.add(farkli_hizmet)

    test_db.commit()

    return {
        "klinik": klinik,
        "admin_user": admin_user,
        "hasta_user": hasta_user,
        "hasta_profil": hasta_profil,
        "hizmet1": hizmet1,
        "hizmet2": hizmet2,
        "farkli_hizmet": farkli_hizmet,
    }


def test_doktor_olustur_hizmetler_ve_varsayilan_plan_ile(client: TestClient, audit_test_data: dict, test_db: Session):
    """
    Doktor oluşturulurken service_ids ve create_default_schedule=True ile
    doktor-hizmet ilişkilerinin ve çalışma planlarının eksiksiz yazıldığını doğrular.
    """
    admin = audit_test_data["admin_user"]
    h1 = audit_test_data["hizmet1"]
    h2 = audit_test_data["hizmet2"]
    token = erisim_tokeni_olustur(veri={"sub": str(admin.id), "role": admin.role.value})

    res = client.post(
        "/api/v1/admin/doctors",
        headers={"Authorization": f"Bearer {token}"},
        json={
          "first_name": "Ahmet",
          "last_name": "Kaya",
          "specialty": "Endodonti Uzmanı",
          "bio": "Test biyografi",
          "service_ids": [h1.id, h2.id],
          "create_default_schedule": True,
        },
    )
    assert res.status_code == 201
    doktor_data = res.json()
    assert doktor_data["first_name"] == "Ahmet"
    assert len(doktor_data["services"]) == 2

    # Veritabanında kontrol et
    db_doktor = test_db.query(Doctor).filter(Doctor.id == doktor_data["id"]).first()
    assert db_doktor is not None
    assert len(db_doktor.services) == 2
    assert len(db_doktor.schedules) == 5  # Pazartesi-Cuma (5 gün)


def test_doktor_olustur_farkli_klinik_hizmeti_reddedilir(client: TestClient, audit_test_data: dict, test_db: Session):
    """
    Farklı kliniğe ait service_id verilirse doktor oluşturma işlemi 400 döner ve atomik olarak geri alınır.
    """
    admin = audit_test_data["admin_user"]
    farkli_hizmet = audit_test_data["farkli_hizmet"]
    token = erisim_tokeni_olustur(veri={"sub": str(admin.id), "role": admin.role.value})

    doktor_sayisi_once = test_db.query(Doctor).count()

    res = client.post(
        "/api/v1/admin/doctors",
        headers={"Authorization": f"Bearer {token}"},
        json={
          "first_name": "Geçersiz",
          "last_name": "Doktor",
          "specialty": "Genel Hekim",
          "service_ids": [farkli_hizmet.id],
          "create_default_schedule": True,
        },
    )
    assert res.status_code == 400
    assert "farklı bir kliniğe ait" in res.json()["detail"]

    # Veritabanına hiç doktor yazılmadığını doğrula (Atomik Rollback)
    doktor_sayisi_sonra = test_db.query(Doctor).count()
    assert doktor_sayisi_sonra == doktor_sayisi_once


def test_doktor_hizmetsiz_hasta_endpoint_bos_liste_doner(client: TestClient, audit_test_data: dict, test_db: Session):
    """
    Hizmeti tanımlanmamış bir doktor için GET /patients/me/doctors/{doctor_id}/services
    endpoint'i 200 OK ve boş liste ([]) dönmelidir.
    """
    klinik = audit_test_data["klinik"]
    hasta = audit_test_data["hasta_user"]

    # Hizmetsiz doktor oluştur
    doktor = Doctor(
        clinic_id=klinik.id,
        first_name="Hizmetsiz",
        last_name="Doktor",
        specialty="Konsültan",
        is_active=True,
    )
    test_db.add(doktor)
    test_db.commit()

    token = erisim_tokeni_olustur(veri={"sub": str(hasta.id), "role": hasta.role.value})

    res = client.get(
        f"/api/v1/patients/me/doctors/{doktor.id}/services",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res.status_code == 200
    assert res.json() == []


def test_ortak_uyumluluk_dogrulamasi_musaitlik_ve_randevu(test_db: Session, audit_test_data: dict):
    """
    validate_doctor_service_eligibility hem musaitlik hem de randevu servisi tarafından
    aynı kurallarla kullanıldığını ve eşleşmeyen çiftlerde 400 Bad Request fırlattığını doğrula.
    """
    klinik = audit_test_data["klinik"]
    h1 = audit_test_data["hizmet1"]

    # Hizmeti olmayan doktor
    doktor = Doctor(
        clinic_id=klinik.id,
        first_name="Sadece",
        last_name="Bakan",
        specialty="Teşhis",
        is_active=True,
    )
    test_db.add(doktor)
    test_db.commit()

    # Eşleşmeyen doktor ve hizmet için 400 bekliyoruz
    with pytest.raises(Exception) as exc_info:
        validate_doctor_service_eligibility(test_db, klinik.id, doktor.id, h1.id)
    assert "Seçilen doktor bu hizmeti vermemektedir" in str(exc_info.value.detail)

    # Hizmet eklenince doğrulama geçmeli
    doktor.services.append(h1)
    test_db.commit()

    d, s = validate_doctor_service_eligibility(test_db, klinik.id, doktor.id, h1.id)
    assert d.id == doktor.id
    assert s.id == h1.id

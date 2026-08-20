"""
Randevu Durum Yaşam Döngüsü (State Machine) ve Yetkilendirme Testleri.

Bu modül Phase 8 durum geçiş kurallarını, 409 Conflict tepkilerini, RBAC yetki denetimlerini ve tenant izolasyonunu kapsar.
"""

from datetime import datetime, timedelta, timezone
from fastapi import status
from app.core.security import erisim_tokeni_olustur
from app.models.appointment import Appointment, AppointmentStatus
from app.models.doctor import Doctor
from app.models.service import Service


def token_header_al(user):
    token = erisim_tokeni_olustur(veri={"sub": str(user.id), "role": user.role.value, "clinic_id": user.clinic_id})
    return {"Authorization": f"Bearer {token}"}


def yardimci_doktor_ve_hizmet(db, clinic_id):
    doktor = Doctor(clinic_id=clinic_id, first_name="Test", last_name="Doktor", specialty="Genel", is_active=True)
    hizmet = Service(clinic_id=clinic_id, name="Test Hizmet", duration_minutes=30, is_active=True)
    db.add_all([doktor, hizmet])
    db.commit()
    db.refresh(doktor)
    db.refresh(hizmet)
    return doktor, hizmet


def yardimci_randevu_olustur(db, clinic_id, patient_id, status_val=AppointmentStatus.PENDING):
    doktor, hizmet = yardimci_doktor_ve_hizmet(db, clinic_id)
    now = datetime.now(timezone.utc) + timedelta(days=2)
    now = now.replace(hour=10, minute=0, second=0, microsecond=0)
    randevu = Appointment(
        clinic_id=clinic_id,
        patient_id=patient_id,
        doctor_id=doktor.id,
        service_id=hizmet.id,
        start_datetime=now,
        end_datetime=now + timedelta(minutes=30),
        status=status_val,
    )
    db.add(randevu)
    db.commit()
    db.refresh(randevu)
    return randevu


def test_gecerli_durum_gecisleri_basarili(client, test_db, ornek_kullanicilar):
    """
    PENDING -> CONFIRMED -> COMPLETED geçişi hem STAFF hem ADMIN tarafından yapılabilmelidir.
    """
    admin_a = ornek_kullanicilar["admin_a"]
    staff_a = ornek_kullanicilar["staff_a"]
    hasta_a_prof = ornek_kullanicilar["hasta_a_profili"]

    randevu = yardimci_randevu_olustur(test_db, admin_a.clinic_id, hasta_a_prof.id)

    # 1. PENDING -> CONFIRMED (Staff yapar)
    res_confirm = client.patch(
        f"/api/v1/admin/appointments/{randevu.id}/status",
        json={"status": "CONFIRMED"},
        headers=token_header_al(staff_a),
    )
    assert res_confirm.status_code == status.HTTP_200_OK
    assert res_confirm.json()["status"] == "CONFIRMED"

    # 2. CONFIRMED -> COMPLETED (Admin yapar)
    res_complete = client.patch(
        f"/api/v1/admin/appointments/{randevu.id}/status",
        json={"status": "COMPLETED"},
        headers=token_header_al(admin_a),
    )
    assert res_complete.status_code == status.HTTP_200_OK
    assert res_complete.json()["status"] == "COMPLETED"


def test_gecersiz_durum_gecisi_409_conflict_dondurur(client, test_db, ornek_kullanicilar):
    """
    COMPLETED veya CANCELLED durumundaki bir randevunun durumu değiştirilemez (409 Conflict).
    """
    admin_a = ornek_kullanicilar["admin_a"]
    hasta_a_prof = ornek_kullanicilar["hasta_a_profili"]

    randevu = yardimci_randevu_olustur(
        test_db, admin_a.clinic_id, hasta_a_prof.id, status_val=AppointmentStatus.COMPLETED
    )

    # COMPLETED -> PENDING denemesi (Geçersiz: 409)
    res = client.patch(
        f"/api/v1/admin/appointments/{randevu.id}/status",
        json={"status": "PENDING"},
        headers=token_header_al(admin_a),
    )
    assert res.status_code == status.HTTP_409_CONFLICT


def test_hasta_admin_randevu_durumunu_degistiremez(client, test_db, ornek_kullanicilar):
    """
    Hasta kullanıcısı /admin/appointments/{id}/status uç noktasına erişemez (403).
    """
    hasta_a = ornek_kullanicilar["hasta_a"]
    hasta_a_prof = ornek_kullanicilar["hasta_a_profili"]

    randevu = yardimci_randevu_olustur(test_db, hasta_a.clinic_id, hasta_a_prof.id)

    res = client.patch(
        f"/api/v1/admin/appointments/{randevu.id}/status",
        json={"status": "CONFIRMED"},
        headers=token_header_al(hasta_a),
    )
    assert res.status_code == status.HTTP_403_FORBIDDEN


def test_capraz_tenant_randevu_durumu_guncelleme_reddedilir(client, test_db, ornek_kullanicilar):
    """
    Klinik B kullanıcısı Klinik A randevusunun durumunu değiştiremez (403).
    """
    admin_a = ornek_kullanicilar["admin_a"]
    admin_b = ornek_kullanicilar["admin_b"]
    hasta_a_prof = ornek_kullanicilar["hasta_a_profili"]

    randevu_a = yardimci_randevu_olustur(test_db, admin_a.clinic_id, hasta_a_prof.id)

    res = client.patch(
        f"/api/v1/admin/appointments/{randevu_a.id}/status",
        json={"status": "CONFIRMED"},
        headers=token_header_al(admin_b),
    )
    assert res.status_code == status.HTTP_403_FORBIDDEN

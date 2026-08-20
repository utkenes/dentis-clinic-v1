"""
Yönetim Ekstra Uç Noktaları (Klinik Randevuları, Hasta Listesi ve Klinik Ayarları) Testleri.

Bu modül Phase 7 için eklenen backend uç noktalarını ve yetkilendirme/tenant izolasyon kurallarını test eder.
"""

from datetime import datetime, timedelta, timezone
from fastapi import status
from app.core.security import erisim_tokeni_olustur


def token_header_al(user):
    token = erisim_tokeni_olustur(veri={"sub": str(user.id), "role": user.role.value, "clinic_id": user.clinic_id})
    return {"Authorization": f"Bearer {token}"}


def test_personel_ve_admin_klinik_randevularini_listeliyor(client, ornek_kullanicilar):
    """
    Hem STAFF hem de ADMIN kullanıcıları kendi kliniğine ait randevuları listeleyebilmelidir.
    """
    admin_a = ornek_kullanicilar["admin_a"]
    staff_a = ornek_kullanicilar["staff_a"]

    res_admin = client.get("/api/v1/admin/appointments", headers=token_header_al(admin_a))
    assert res_admin.status_code == status.HTTP_200_OK
    assert isinstance(res_admin.json(), list)

    res_staff = client.get("/api/v1/admin/appointments", headers=token_header_al(staff_a))
    assert res_staff.status_code == status.HTTP_200_OK
    assert isinstance(res_staff.json(), list)


def test_hasta_admin_randevu_listesine_erisemez(client, ornek_kullanicilar):
    """
    Hasta kullanıcısı /admin/appointments uç noktasına erişememeli (403).
    """
    hasta_a = ornek_kullanicilar["hasta_a"]
    res = client.get("/api/v1/admin/appointments", headers=token_header_al(hasta_a))
    assert res.status_code == status.HTTP_403_FORBIDDEN


def test_klinik_a_kullanicisi_klinik_b_randevularini_goremez(client, ornek_kullanicilar):
    """
    Klinik A kullanıcısının isteği sadece Klinik A randevularını döndürür, Klinik B randevularını görmez.
    """
    admin_a = ornek_kullanicilar["admin_a"]
    res_a = client.get("/api/v1/admin/appointments", headers=token_header_al(admin_a))
    assert res_a.status_code == status.HTTP_200_OK
    for item in res_a.json():
        assert item["clinic_id"] == admin_a.clinic_id


def test_personel_ve_admin_hastalari_listeliyor(client, ornek_kullanicilar):
    """
    Hem STAFF hem ADMIN hastaları listeler; appointment_count alanını içerir.
    """
    staff_a = ornek_kullanicilar["staff_a"]
    res = client.get("/api/v1/admin/patients", headers=token_header_al(staff_a))
    assert res.status_code == status.HTTP_200_OK
    patients = res.json()
    assert isinstance(patients, list)
    if len(patients) > 0:
        assert "appointment_count" in patients[0]


def test_klinik_bilgisi_al_ve_guncelle(client, ornek_kullanicilar):
    """
    Klinik profilini alma (STAFF/ADMIN) ve güncelleme (ADMIN only, STAFF 403) testi.
    """
    admin_a = ornek_kullanicilar["admin_a"]
    staff_a = ornek_kullanicilar["staff_a"]

    # Profil getirme
    res_get = client.get("/api/v1/admin/clinic", headers=token_header_al(staff_a))
    assert res_get.status_code == status.HTTP_200_OK
    clinic_data = res_get.json()
    assert clinic_data["id"] == staff_a.clinic_id

    # Admin güncelleme
    update_payload = {"phone": "+90 212 999 8877", "name": "Guncel Klinik Adı"}
    res_update = client.patch("/api/v1/admin/clinic", json=update_payload, headers=token_header_al(admin_a))
    assert res_update.status_code == status.HTTP_200_OK
    assert res_update.json()["phone"] == "+90 212 999 8877"

    # Staff güncelleme denemesi (Engellenmeli: 403)
    res_staff_update = client.patch("/api/v1/admin/clinic", json=update_payload, headers=token_header_al(staff_a))
    assert res_staff_update.status_code == status.HTTP_403_FORBIDDEN

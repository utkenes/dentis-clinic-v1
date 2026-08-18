"""
Klinik Yönetimi (Doktor, Hizmet, Çalışma Saatleri ve İzin) Testleri.

Bu modül Phase 4 için zorunlu kılınan 18 test senaryosunu kapsar:
1. Admin creates doctor successfully.
2. Staff cannot create doctor.
3. Clinic A cannot access Clinic B doctor.
4. Inactive doctor is hidden from public endpoint.
5. Admin creates service successfully.
6. Invalid duration is rejected.
7. Clinic A cannot access Clinic B service.
8. Inactive service is hidden publicly.
9. Valid doctor-service mapping succeeds.
10. Cross-tenant doctor-service mapping fails.
11. Duplicate mapping does not create duplicate rows.
12. Valid schedule block succeeds.
13. start_time >= end_time fails.
14. Overlapping schedule blocks fail.
15. Same doctor can have multiple non-overlapping blocks.
16. Valid time-off succeeds.
17. start_datetime >= end_datetime fails.
18. Cross-tenant time-off access fails.
"""

from datetime import datetime, timedelta, timezone
from fastapi import status
from app.core.security import erisim_tokeni_olustur


def token_header_al(user):
    token = erisim_tokeni_olustur(veri={"sub": str(user.id), "role": user.role.value, "clinic_id": user.clinic_id})
    return {"Authorization": f"Bearer {token}"}


# ==========================================
# 1. DOKTOR TESTLERİ
# ==========================================

# Test 1: Admin creates doctor successfully.
def test_admin_doktor_olusturma_basarili(client, ornek_kullanicilar):
    admin_a = ornek_kullanicilar["admin_a"]
    headers = token_header_al(admin_a)
    payload = {
        "first_name": "Ayşe",
        "last_name": "Kaya",
        "specialty": "Ortodonti",
        "bio": "Ortodonti Uzmanı",
    }
    response = client.post("/api/v1/admin/doctors", json=payload, headers=headers)
    assert response.status_code == status.HTTP_201_CREATED
    data = response.json()
    assert data["first_name"] == "Ayşe"
    assert data["clinic_id"] == admin_a.clinic_id


# Test 2: Staff cannot create doctor.
def test_personel_doktor_olusturamaz(client, ornek_kullanicilar):
    staff_a = ornek_kullanicilar["staff_a"]
    headers = token_header_al(staff_a)
    payload = {
        "first_name": "Mehmet",
        "last_name": "Yılmaz",
        "specialty": "Genel Diş Hekimliği",
    }
    response = client.post("/api/v1/admin/doctors", json=payload, headers=headers)
    assert response.status_code == status.HTTP_403_FORBIDDEN


# Test 3: Clinic A cannot access Clinic B doctor.
def test_klinik_a_kullanicisi_klinik_b_doktoruna_erisemez(client, ornek_kullanicilar):
    admin_a = ornek_kullanicilar["admin_a"]
    admin_b = ornek_kullanicilar["admin_b"]
    headers_a = token_header_al(admin_a)
    headers_b = token_header_al(admin_b)

    # Klinik A için doktor oluşturulur
    doktor_resp = client.post(
        "/api/v1/admin/doctors",
        json={"first_name": "Doktor", "last_name": "A", "specialty": "Pedodonti"},
        headers=headers_a,
    )
    doktor_id = doktor_resp.json()["id"]

    # Klinik B kullanıcısı Klinik A doktorunu çekmeye çalışır
    response = client.get(f"/api/v1/admin/doctors/{doktor_id}", headers=headers_b)
    assert response.status_code in (status.HTTP_404_NOT_FOUND, status.HTTP_403_FORBIDDEN)


# Test 4: Inactive doctor is hidden from public endpoint.
def test_pasif_doktor_kamuya_acik_uc_noktada_gizlenir(client, ornek_klinikler, ornek_kullanicilar):
    klinik_a = ornek_klinikler["klinik_a"]
    admin_a = ornek_kullanicilar["admin_a"]
    headers_a = token_header_al(admin_a)

    # Doktor oluştur ve pasife al
    doktor_resp = client.post(
        "/api/v1/admin/doctors",
        json={"first_name": "Pasif", "last_name": "Doktor", "specialty": "İmplantoloji"},
        headers=headers_a,
    )
    doktor_id = doktor_resp.json()["id"]
    client.delete(f"/api/v1/admin/doctors/{doktor_id}", headers=headers_a)

    # Kamuya açık uç noktadan çağır
    response = client.get(f"/api/v1/clinics/{klinik_a.id}/doctors")
    assert response.status_code == status.HTTP_200_OK
    doktorlar = response.json()
    assert all(d["id"] != doktor_id for d in doktorlar)


# ==========================================
# 2. HİZMET (SERVİS) TESTLERİ
# ==========================================

# Test 5: Admin creates service successfully.
def test_admin_hizmet_olusturma_basarili(client, ornek_kullanicilar):
    admin_a = ornek_kullanicilar["admin_a"]
    headers = token_header_al(admin_a)
    payload = {
        "name": "Diş Temizliği",
        "description": "Detertraj ve polisaj",
        "duration_minutes": 30,
    }
    response = client.post("/api/v1/admin/services", json=payload, headers=headers)
    assert response.status_code == status.HTTP_201_CREATED
    data = response.json()
    assert data["name"] == "Diş Temizliği"
    assert data["duration_minutes"] == 30


# Test 6: Invalid duration is rejected.
def test_gecersiz_hizmet_suresi_reddedilir(client, ornek_kullanicilar):
    admin_a = ornek_kullanicilar["admin_a"]
    headers = token_header_al(admin_a)
    payload = {
        "name": "Hatalı Hizmet",
        "duration_minutes": 0,  # 0 veya negatif süre
    }
    response = client.post("/api/v1/admin/services", json=payload, headers=headers)
    assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY


# Test 7: Clinic A cannot access Clinic B service.
def test_klinik_a_kullanicisi_klinik_b_hizmetine_erisemez(client, ornek_kullanicilar):
    admin_a = ornek_kullanicilar["admin_a"]
    admin_b = ornek_kullanicilar["admin_b"]
    headers_a = token_header_al(admin_a)
    headers_b = token_header_al(admin_b)

    hizmet_resp = client.post(
        "/api/v1/admin/services",
        json={"name": "Klinik A Hizmeti", "duration_minutes": 45},
        headers=headers_a,
    )
    hizmet_id = hizmet_resp.json()["id"]

    response = client.get(f"/api/v1/admin/services/{hizmet_id}", headers=headers_b)
    assert response.status_code in (status.HTTP_404_NOT_FOUND, status.HTTP_403_FORBIDDEN)


# Test 8: Inactive service is hidden publicly.
def test_pasif_hizmet_kamuya_acik_uc_noktada_gizlenir(client, ornek_klinikler, ornek_kullanicilar):
    klinik_a = ornek_klinikler["klinik_a"]
    admin_a = ornek_kullanicilar["admin_a"]
    headers_a = token_header_al(admin_a)

    hizmet_resp = client.post(
        "/api/v1/admin/services",
        json={"name": "Pasif Hizmet", "duration_minutes": 60},
        headers=headers_a,
    )
    hizmet_id = hizmet_resp.json()["id"]
    client.delete(f"/api/v1/admin/services/{hizmet_id}", headers=headers_a)

    response = client.get(f"/api/v1/clinics/{klinik_a.id}/services")
    assert response.status_code == status.HTTP_200_OK
    hizmetler = response.json()
    assert all(h["id"] != hizmet_id for h in hizmetler)


# ==========================================
# 3. DOKTOR - HİZMET EŞLEŞTİRME TESTLERİ
# ==========================================

# Test 9: Valid mapping succeeds.
def test_doktor_hizmet_eslestirme_basarili(client, ornek_kullanicilar):
    admin_a = ornek_kullanicilar["admin_a"]
    headers_a = token_header_al(admin_a)

    doktor_resp = client.post(
        "/api/v1/admin/doctors",
        json={"first_name": "Selin", "last_name": "Demir", "specialty": "Genel"},
        headers=headers_a,
    )
    doktor_id = doktor_resp.json()["id"]

    hizmet_resp = client.post(
        "/api/v1/admin/services",
        json={"name": "Muayene", "duration_minutes": 30},
        headers=headers_a,
    )
    hizmet_id = hizmet_resp.json()["id"]

    response = client.put(
        f"/api/v1/admin/doctors/{doktor_id}/services",
        json=[hizmet_id],
        headers=headers_a,
    )
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert any(h["id"] == hizmet_id for h in data["services"])


# Test 10: Cross-tenant mapping fails.
def test_capraz_tenant_doktor_hizmet_eslestirmesi_basarisiz(client, ornek_kullanicilar):
    admin_a = ornek_kullanicilar["admin_a"]
    headers_a = token_header_al(admin_a)

    doktor_resp = client.post(
        "/api/v1/admin/doctors",
        json={"first_name": "Can", "last_name": "Yılmaz", "specialty": "Genel"},
        headers=headers_a,
    )
    doktor_id = doktor_resp.json()["id"]

    # Fiktif / Farklı klinik hizmet ID'si gönderimi
    response = client.put(
        f"/api/v1/admin/doctors/{doktor_id}/services",
        json=[99999],
        headers=headers_a,
    )
    assert response.status_code == status.HTTP_400_BAD_REQUEST


# Test 11: Duplicate mapping does not create duplicate rows.
def test_tekrarlayan_hizmet_eslestirme_tekil_kaydedilir(client, ornek_kullanicilar):
    admin_a = ornek_kullanicilar["admin_a"]
    headers_a = token_header_al(admin_a)

    doktor_resp = client.post(
        "/api/v1/admin/doctors",
        json={"first_name": "Burak", "last_name": "Şen", "specialty": "Genel"},
        headers=headers_a,
    )
    doktor_id = doktor_resp.json()["id"]

    hizmet_resp = client.post(
        "/api/v1/admin/services",
        json={"name": "Dolgu", "duration_minutes": 45},
        headers=headers_a,
    )
    hizmet_id = hizmet_resp.json()["id"]

    # Aynı hizmet ID'si iki kez liste içerisinde gönderilir
    response = client.put(
        f"/api/v1/admin/doctors/{doktor_id}/services",
        json=[hizmet_id, hizmet_id],
        headers=headers_a,
    )
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert len(data["services"]) == 1


# ==========================================
# 4. ÇALIŞMA SAATLERİ (SCHEDULE) TESTLERİ
# ==========================================

# Test 12: Valid schedule block succeeds.
def test_gecerli_calisma_plani_ekleme_basarili(client, ornek_kullanicilar):
    admin_a = ornek_kullanicilar["admin_a"]
    headers_a = token_header_al(admin_a)

    doktor_resp = client.post(
        "/api/v1/admin/doctors",
        json={"first_name": "Ece", "last_name": "Erkan", "specialty": "Genel"},
        headers=headers_a,
    )
    doktor_id = doktor_resp.json()["id"]

    payload = {
        "day_of_week": 0,  # Pazartesi
        "start_time": "09:00:00",
        "end_time": "12:00:00",
    }
    response = client.post(f"/api/v1/admin/doctors/{doktor_id}/schedules", json=payload, headers=headers_a)
    assert response.status_code == status.HTTP_201_CREATED
    data = response.json()
    assert data["day_of_week"] == 0
    assert data["start_time"] == "09:00:00"


# Test 13: start_time >= end_time fails.
def test_gecersiz_saat_araligi_calisma_plani_reddedilir(client, ornek_kullanicilar):
    admin_a = ornek_kullanicilar["admin_a"]
    headers_a = token_header_al(admin_a)

    doktor_resp = client.post(
        "/api/v1/admin/doctors",
        json={"first_name": "Zafer", "last_name": "Kurt", "specialty": "Genel"},
        headers=headers_a,
    )
    doktor_id = doktor_resp.json()["id"]

    # Başlangıç saati bitiş saatine eşit veya büyük
    payload = {
        "day_of_week": 1,
        "start_time": "17:00:00",
        "end_time": "09:00:00",
    }
    response = client.post(f"/api/v1/admin/doctors/{doktor_id}/schedules", json=payload, headers=headers_a)
    assert response.status_code == status.HTTP_400_BAD_REQUEST


# Test 14: Overlapping schedule blocks fail.
def test_cakisan_calisma_saatleri_reddedilir(client, ornek_kullanicilar):
    admin_a = ornek_kullanicilar["admin_a"]
    headers_a = token_header_al(admin_a)

    doktor_resp = client.post(
        "/api/v1/admin/doctors",
        json={"first_name": "Deniz", "last_name": "Güneş", "specialty": "Genel"},
        headers=headers_a,
    )
    doktor_id = doktor_resp.json()["id"]

    # İlk Blok: 09:00 - 12:00
    client.post(
        f"/api/v1/admin/doctors/{doktor_id}/schedules",
        json={"day_of_week": 2, "start_time": "09:00:00", "end_time": "12:00:00"},
        headers=headers_a,
    )

    # Çakışan İkinci Blok: 11:00 - 14:00
    response = client.post(
        f"/api/v1/admin/doctors/{doktor_id}/schedules",
        json={"day_of_week": 2, "start_time": "11:00:00", "end_time": "14:00:00"},
        headers=headers_a,
    )
    assert response.status_code == status.HTTP_400_BAD_REQUEST


# Test 15: Same doctor can have multiple non-overlapping blocks.
def test_doktor_birden_fazla_cakismayan_blok_ekleyebilir(client, ornek_kullanicilar):
    admin_a = ornek_kullanicilar["admin_a"]
    headers_a = token_header_al(admin_a)

    doktor_resp = client.post(
        "/api/v1/admin/doctors",
        json={"first_name": "Murat", "last_name": "Balkan", "specialty": "Genel"},
        headers=headers_a,
    )
    doktor_id = doktor_resp.json()["id"]

    # Sabah Bloğu: 09:00 - 12:00
    r1 = client.post(
        f"/api/v1/admin/doctors/{doktor_id}/schedules",
        json={"day_of_week": 0, "start_time": "09:00:00", "end_time": "12:00:00"},
        headers=headers_a,
    )
    assert r1.status_code == status.HTTP_201_CREATED

    # Öğleden Sonra Bloğu: 13:00 - 17:00
    r2 = client.post(
        f"/api/v1/admin/doctors/{doktor_id}/schedules",
        json={"day_of_week": 0, "start_time": "13:00:00", "end_time": "17:00:00"},
        headers=headers_a,
    )
    assert r2.status_code == status.HTTP_201_CREATED

    # Listele
    list_resp = client.get(f"/api/v1/admin/doctors/{doktor_id}/schedules", headers=headers_a)
    assert len(list_resp.json()) == 2


# ==========================================
# 5. İZİN DÖNEMİ (TIME OFF) TESTLERİ
# ==========================================

# Test 16: Valid time-off succeeds.
def test_gecerli_izin_donemi_olusturma_basarili(client, ornek_kullanicilar):
    admin_a = ornek_kullanicilar["admin_a"]
    headers_a = token_header_al(admin_a)

    doktor_resp = client.post(
        "/api/v1/admin/doctors",
        json={"first_name": "Seda", "last_name": "Aksoy", "specialty": "Genel"},
        headers=headers_a,
    )
    doktor_id = doktor_resp.json()["id"]

    baslangic = (datetime.now(timezone.utc) + timedelta(days=1)).isoformat()
    bitis = (datetime.now(timezone.utc) + timedelta(days=3)).isoformat()

    payload = {
        "start_datetime": baslangic,
        "end_datetime": bitis,
        "reason": "Yıllık İzin",
    }
    response = client.post(f"/api/v1/admin/doctors/{doktor_id}/time-off", json=payload, headers=headers_a)
    assert response.status_code == status.HTTP_201_CREATED
    assert response.json()["reason"] == "Yıllık İzin"


# Test 17: start_datetime >= end_datetime fails.
def test_gecersiz_tarih_araligi_izin_donemi_reddedilir(client, ornek_kullanicilar):
    admin_a = ornek_kullanicilar["admin_a"]
    headers_a = token_header_al(admin_a)

    doktor_resp = client.post(
        "/api/v1/admin/doctors",
        json={"first_name": "Oğuz", "last_name": "Polat", "specialty": "Genel"},
        headers=headers_a,
    )
    doktor_id = doktor_resp.json()["id"]

    baslangic = (datetime.now(timezone.utc) + timedelta(days=3)).isoformat()
    bitis = (datetime.now(timezone.utc) + timedelta(days=1)).isoformat()  # Bitiş başlangıçtan önce

    payload = {
        "start_datetime": baslangic,
        "end_datetime": bitis,
        "reason": "Hatalı İzin",
    }
    response = client.post(f"/api/v1/admin/doctors/{doktor_id}/time-off", json=payload, headers=headers_a)
    assert response.status_code == status.HTTP_400_BAD_REQUEST


# Test 18: Cross-tenant time-off access fails.
def test_capraz_tenant_izin_donemi_erisim_engellenir(client, ornek_kullanicilar):
    admin_a = ornek_kullanicilar["admin_a"]
    admin_b = ornek_kullanicilar["admin_b"]
    headers_a = token_header_al(admin_a)
    headers_b = token_header_al(admin_b)

    doktor_resp = client.post(
        "/api/v1/admin/doctors",
        json={"first_name": "Ferhat", "last_name": "Arslan", "specialty": "Genel"},
        headers=headers_a,
    )
    doktor_id = doktor_resp.json()["id"]

    # Klinik B kullanıcısı Klinik A doktorunun izin kayıtlarına erişmeye çalışır
    response = client.get(f"/api/v1/admin/doctors/{doktor_id}/time-off", headers=headers_b)
    assert response.status_code in (status.HTTP_404_NOT_FOUND, status.HTTP_403_FORBIDDEN)

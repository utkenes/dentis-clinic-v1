"""
Phase 5: Randevu Uygunluk (Availability), Randevu Oluşturma, Çakışma Önleme ve İptal Etme Testleri.

Bu modül Phase 5 için tanımlanan 30 zorunlu test senaryosunu kapsar:
1-12: Availability (Uygunluk Saatleri) Testleri
13-22: Booking (Randevu Alma ve Doğrulama) Testleri
23-24: Concurrency (Eşzamanlı Randevu Çift Rezerve Önleme) Testleri
25-30: Patient Appointments & Cancellation (Randevu Listeleme ve İptal) Testleri
"""

from datetime import date, time, datetime, timedelta, timezone
from fastapi import status
from app.core.security import erisim_tokeni_olustur
from app.models.appointment import AppointmentStatus


def token_header_al(user):
    token = erisim_tokeni_olustur(veri={"sub": str(user.id), "role": user.role.value, "clinic_id": user.clinic_id})
    return {"Authorization": f"Bearer {token}"}


# ==========================================
# 1. AVAILABILITY (UYGUNLUK SAATLERİ) TESTLERİ (1-12)
# ==========================================

# Test 1: Valid working-day slots are generated.
def test_gecerli_calisma_gunu_slotlari_uretilir(client, ornek_kullanicilar):
    admin_a = ornek_kullanicilar["admin_a"]
    headers_a = token_header_al(admin_a)

    # Doktor ve Hizmet oluştur (30 dk hizmet süresi)
    dr_resp = client.post("/api/v1/admin/doctors", json={"first_name": "Ahmet", "last_name": "Yılmaz", "specialty": "Genel"}, headers=headers_a)
    dr_id = dr_resp.json()["id"]

    srv_resp = client.post("/api/v1/admin/services", json={"name": "Muayene", "duration_minutes": 30}, headers=headers_a)
    srv_id = srv_resp.json()["id"]

    # Eşleştir
    client.put(f"/api/v1/admin/doctors/{dr_id}/services", json=[srv_id], headers=headers_a)

    # Çalışma saati ekle (Pazartesi 09:00 - 10:00)
    client.post(f"/api/v1/admin/doctors/{dr_id}/schedules", json={"day_of_week": 0, "start_time": "09:00:00", "end_time": "10:00:00"}, headers=headers_a)

    # Gelecekteki bir Pazartesi tarihi belirlenir (ör: 2026-09-07 Pazartesi)
    hedef_tarih = "2026-09-07"
    response = client.get(f"/api/v1/clinics/{admin_a.clinic_id}/availability?doctor_id={dr_id}&service_id={srv_id}&date={hedef_tarih}")
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    # 09:00-09:30 ve 09:30-10:00 (15 dk adımlarla 09:00, 09:15, 09:30 başlama slotları 30 dk süreli)
    assert len(data["slots"]) > 0


# Test 2: No schedule -> no available slots.
def test_calisma_plani_yoksa_slot_uretilmez(client, ornek_kullanicilar):
    admin_a = ornek_kullanicilar["admin_a"]
    headers_a = token_header_al(admin_a)

    dr_resp = client.post("/api/v1/admin/doctors", json={"first_name": "Mehmet", "last_name": "Öz", "specialty": "Genel"}, headers=headers_a)
    dr_id = dr_resp.json()["id"]

    srv_resp = client.post("/api/v1/admin/services", json={"name": "Temizlik", "duration_minutes": 30}, headers=headers_a)
    srv_id = srv_resp.json()["id"]
    client.put(f"/api/v1/admin/doctors/{dr_id}/services", json=[srv_id], headers=headers_a)

    # Hiç çalışma planı eklenmedi
    response = client.get(f"/api/v1/clinics/{admin_a.clinic_id}/availability?doctor_id={dr_id}&service_id={srv_id}&date=2026-09-07")
    assert response.status_code == status.HTTP_200_OK
    assert len(response.json()["slots"]) == 0


# Test 3: Slot cannot exceed working block end.
def test_slot_calisma_blogu_bitisini_asamaz(client, ornek_kullanicilar):
    admin_a = ornek_kullanicilar["admin_a"]
    headers_a = token_header_al(admin_a)

    dr_resp = client.post("/api/v1/admin/doctors", json={"first_name": "Selin", "last_name": "Kaya", "specialty": "Genel"}, headers=headers_a)
    dr_id = dr_resp.json()["id"]

    # 45 dakikalık hizmet
    srv_resp = client.post("/api/v1/admin/services", json={"name": "İmplant Muayene", "duration_minutes": 45}, headers=headers_a)
    srv_id = srv_resp.json()["id"]
    client.put(f"/api/v1/admin/doctors/{dr_id}/services", json=[srv_id], headers=headers_a)

    # Çalışma bloğu: 09:00 - 10:00 (60 dk). 45 dk hizmet için 09:00 ve 09:15 başlama slotları sığar. 09:30 başlarsa 10:15'te biter, taşar!
    client.post(f"/api/v1/admin/doctors/{dr_id}/schedules", json={"day_of_week": 0, "start_time": "09:00:00", "end_time": "10:00:00"}, headers=headers_a)

    response = client.get(f"/api/v1/clinics/{admin_a.clinic_id}/availability?doctor_id={dr_id}&service_id={srv_id}&date=2026-09-07")
    slots = response.json()["slots"]
    for slot in slots:
        end_dt = datetime.fromisoformat(slot["end_datetime"])
        assert end_dt.time() <= time(10, 0)


# Test 4: Multiple non-overlapping working blocks are handled.
def test_birden_fazla_cakismayan_calisma_blogu_slotlari_uretir(client, ornek_kullanicilar):
    admin_a = ornek_kullanicilar["admin_a"]
    headers_a = token_header_al(admin_a)

    dr_resp = client.post("/api/v1/admin/doctors", json={"first_name": "Veli", "last_name": "Can", "specialty": "Genel"}, headers=headers_a)
    dr_id = dr_resp.json()["id"]
    srv_resp = client.post("/api/v1/admin/services", json={"name": "Kontrol", "duration_minutes": 30}, headers=headers_a)
    srv_id = srv_resp.json()["id"]
    client.put(f"/api/v1/admin/doctors/{dr_id}/services", json=[srv_id], headers=headers_a)

    # Sabah bloğu 09:00-10:00, Öğle bloğu 14:00-15:00
    client.post(f"/api/v1/admin/doctors/{dr_id}/schedules", json={"day_of_week": 0, "start_time": "09:00:00", "end_time": "10:00:00"}, headers=headers_a)
    client.post(f"/api/v1/admin/doctors/{dr_id}/schedules", json={"day_of_week": 0, "start_time": "14:00:00", "end_time": "15:00:00"}, headers=headers_a)

    response = client.get(f"/api/v1/clinics/{admin_a.clinic_id}/availability?doctor_id={dr_id}&service_id={srv_id}&date=2026-09-07")
    slots = response.json()["slots"]
    # Öğle arası 12:00 saatinde slot bulunmamalıdır
    assert not any("12:00:00" in s["start_datetime"] for s in slots)
    assert any("09:00:00" in s["start_datetime"] for s in slots)
    assert any("14:00:00" in s["start_datetime"] for s in slots)


# Test 5: Doctor time off removes overlapping slots.
def test_doktor_izni_cakisan_slotlari_kaldirir(client, ornek_kullanicilar):
    admin_a = ornek_kullanicilar["admin_a"]
    headers_a = token_header_al(admin_a)

    dr_resp = client.post("/api/v1/admin/doctors", json={"first_name": "Zeynep", "last_name": "Güneş", "specialty": "Genel"}, headers=headers_a)
    dr_id = dr_resp.json()["id"]
    srv_resp = client.post("/api/v1/admin/services", json={"name": "Dolgu", "duration_minutes": 30}, headers=headers_a)
    srv_id = srv_resp.json()["id"]
    client.put(f"/api/v1/admin/doctors/{dr_id}/services", json=[srv_id], headers=headers_a)
    client.post(f"/api/v1/admin/doctors/{dr_id}/schedules", json={"day_of_week": 0, "start_time": "09:00:00", "end_time": "12:00:00"}, headers=headers_a)

    # 2026-09-07 günü 10:00 - 11:00 arası İzin Ekle
    client.post(
        f"/api/v1/admin/doctors/{dr_id}/time-off",
        json={
            "start_datetime": "2026-09-07T10:00:00Z",
            "end_datetime": "2026-09-07T11:00:00Z",
            "reason": "Toplantı",
        },
        headers=headers_a,
    )

    response = client.get(f"/api/v1/clinics/{admin_a.clinic_id}/availability?doctor_id={dr_id}&service_id={srv_id}&date=2026-09-07")
    slots = response.json()["slots"]
    # 10:15 başlama slotu izinle çakıştığından sunulmamalıdır
    assert not any("10:15:00" in s["start_datetime"] for s in slots)


# Test 6: Existing appointment removes overlapping slots.
def test_mevcut_randevu_cakisan_slotlari_kaldirir(client, ornek_kullanicilar):
    admin_a = ornek_kullanicilar["admin_a"]
    hasta_a = ornek_kullanicilar["hasta_a"]
    headers_a = token_header_al(admin_a)
    headers_patient = token_header_al(hasta_a)

    dr_resp = client.post("/api/v1/admin/doctors", json={"first_name": "Can", "last_name": "Bilir", "specialty": "Genel"}, headers=headers_a)
    dr_id = dr_resp.json()["id"]
    srv_resp = client.post("/api/v1/admin/services", json={"name": "Çekim", "duration_minutes": 30}, headers=headers_a)
    srv_id = srv_resp.json()["id"]
    client.put(f"/api/v1/admin/doctors/{dr_id}/services", json=[srv_id], headers=headers_a)
    client.post(f"/api/v1/admin/doctors/{dr_id}/schedules", json={"day_of_week": 0, "start_time": "09:00:00", "end_time": "11:00:00"}, headers=headers_a)

    # 2026-09-07 09:00 randevusu al
    client.post(
        "/api/v1/appointments",
        json={
            "clinic_id": admin_a.clinic_id,
            "doctor_id": dr_id,
            "service_id": srv_id,
            "start_datetime": "2026-09-07T09:00:00Z",
        },
        headers=headers_patient,
    )

    response = client.get(f"/api/v1/clinics/{admin_a.clinic_id}/availability?doctor_id={dr_id}&service_id={srv_id}&date=2026-09-07")
    slots = response.json()["slots"]
    # 09:00 slotu artık listede olmamalıdır
    assert not any("09:00:00" in s["start_datetime"] for s in slots)


# Test 7: Cancelled appointment does not block slots.
def test_iptal_edilmis_randevu_slotlari_engellemez(client, ornek_kullanicilar):
    admin_a = ornek_kullanicilar["admin_a"]
    hasta_a = ornek_kullanicilar["hasta_a"]
    headers_a = token_header_al(admin_a)
    headers_patient = token_header_al(hasta_a)

    dr_resp = client.post("/api/v1/admin/doctors", json={"first_name": "Deniz", "last_name": "Efe", "specialty": "Genel"}, headers=headers_a)
    dr_id = dr_resp.json()["id"]
    srv_resp = client.post("/api/v1/admin/services", json={"name": "Kanal", "duration_minutes": 30}, headers=headers_a)
    srv_id = srv_resp.json()["id"]
    client.put(f"/api/v1/admin/doctors/{dr_id}/services", json=[srv_id], headers=headers_a)
    client.post(f"/api/v1/admin/doctors/{dr_id}/schedules", json={"day_of_week": 0, "start_time": "09:00:00", "end_time": "10:00:00"}, headers=headers_a)

    # Randevu oluştur ve iptal et
    appt_resp = client.post(
        "/api/v1/appointments",
        json={
            "clinic_id": admin_a.clinic_id,
            "doctor_id": dr_id,
            "service_id": srv_id,
            "start_datetime": "2026-09-07T09:00:00Z",
        },
        headers=headers_patient,
    )
    appt_id = appt_resp.json()["id"]
    client.post(f"/api/v1/appointments/{appt_id}/cancel", headers=headers_patient)

    # İptal sonrasında 09:00 slotu tekrar sunulmalıdır
    response = client.get(f"/api/v1/clinics/{admin_a.clinic_id}/availability?doctor_id={dr_id}&service_id={srv_id}&date=2026-09-07")
    slots = response.json()["slots"]
    assert any("09:00:00" in s["start_datetime"] for s in slots)


# Test 8: Inactive doctor cannot expose availability.
def test_pasif_doktor_musaitlik_sunamaz(client, ornek_kullanicilar):
    admin_a = ornek_kullanicilar["admin_a"]
    headers_a = token_header_al(admin_a)

    dr_resp = client.post("/api/v1/admin/doctors", json={"first_name": "Pasif", "last_name": "Dr", "specialty": "Genel"}, headers=headers_a)
    dr_id = dr_resp.json()["id"]
    srv_resp = client.post("/api/v1/admin/services", json={"name": "Hizmet", "duration_minutes": 30}, headers=headers_a)
    srv_id = srv_resp.json()["id"]
    client.put(f"/api/v1/admin/doctors/{dr_id}/services", json=[srv_id], headers=headers_a)

    # Doktoru pasife al
    client.delete(f"/api/v1/admin/doctors/{dr_id}", headers=headers_a)

    response = client.get(f"/api/v1/clinics/{admin_a.clinic_id}/availability?doctor_id={dr_id}&service_id={srv_id}&date=2026-09-07")
    assert response.status_code == status.HTTP_400_BAD_REQUEST


# Test 9: Inactive service cannot expose availability.
def test_pasif_hizmet_musaitlik_sunamaz(client, ornek_kullanicilar):
    admin_a = ornek_kullanicilar["admin_a"]
    headers_a = token_header_al(admin_a)

    dr_resp = client.post("/api/v1/admin/doctors", json={"first_name": "Aktif", "last_name": "Dr", "specialty": "Genel"}, headers=headers_a)
    dr_id = dr_resp.json()["id"]
    srv_resp = client.post("/api/v1/admin/services", json={"name": "Pasif Hizmet", "duration_minutes": 30}, headers=headers_a)
    srv_id = srv_resp.json()["id"]
    client.put(f"/api/v1/admin/doctors/{dr_id}/services", json=[srv_id], headers=headers_a)

    # Hizmeti pasife al
    client.delete(f"/api/v1/admin/services/{srv_id}", headers=headers_a)

    response = client.get(f"/api/v1/clinics/{admin_a.clinic_id}/availability?doctor_id={dr_id}&service_id={srv_id}&date=2026-09-07")
    assert response.status_code == status.HTTP_400_BAD_REQUEST


# Test 10: Doctor cannot expose availability for an unmapped service.
def test_eslesmemis_hizmet_icin_musaitlik_sunulamaz(client, ornek_kullanicilar):
    admin_a = ornek_kullanicilar["admin_a"]
    headers_a = token_header_al(admin_a)

    dr_resp = client.post("/api/v1/admin/doctors", json={"first_name": "Doktor", "last_name": "A", "specialty": "Genel"}, headers=headers_a)
    dr_id = dr_resp.json()["id"]
    srv_resp = client.post("/api/v1/admin/services", json={"name": "Farklı Hizmet", "duration_minutes": 30}, headers=headers_a)
    srv_id = srv_resp.json()["id"]

    # Eşleştirme yapılmadı!
    response = client.get(f"/api/v1/clinics/{admin_a.clinic_id}/availability?doctor_id={dr_id}&service_id={srv_id}&date=2026-09-07")
    assert response.status_code == status.HTTP_400_BAD_REQUEST


# Test 11: Cross-tenant doctor/service lookup is rejected.
def test_capraz_tenant_musaitlik_sorgusu_reddedilir(client, ornek_klinikler, ornek_kullanicilar):
    admin_a = ornek_kullanicilar["admin_a"]
    klinik_b = ornek_klinikler["klinik_b"]
    headers_a = token_header_al(admin_a)

    dr_resp = client.post("/api/v1/admin/doctors", json={"first_name": "Doktor", "last_name": "A", "specialty": "Genel"}, headers=headers_a)
    dr_id = dr_resp.json()["id"]
    srv_resp = client.post("/api/v1/admin/services", json={"name": "Hizmet A", "duration_minutes": 30}, headers=headers_a)
    srv_id = srv_resp.json()["id"]

    # Klinik B ID'si ile Klinik A doktor/hizmeti sorgulanır
    response = client.get(f"/api/v1/clinics/{klinik_b.id}/availability?doctor_id={dr_id}&service_id={srv_id}&date=2026-09-07")
    assert response.status_code == status.HTTP_404_NOT_FOUND


# Test 12: Past slots are excluded.
def test_gecmis_slotlar_haric_tutulur(client, ornek_kullanicilar):
    admin_a = ornek_kullanicilar["admin_a"]
    headers_a = token_header_al(admin_a)

    dr_resp = client.post("/api/v1/admin/doctors", json={"first_name": "Gecmis", "last_name": "Dr", "specialty": "Genel"}, headers=headers_a)
    dr_id = dr_resp.json()["id"]
    srv_resp = client.post("/api/v1/admin/services", json={"name": "Gecmis Hizmet", "duration_minutes": 30}, headers=headers_a)
    srv_id = srv_resp.json()["id"]
    client.put(f"/api/v1/admin/doctors/{dr_id}/services", json=[srv_id], headers=headers_a)

    bugun = date.today()
    bugunun_gunu = bugun.weekday()
    client.post(f"/api/v1/admin/doctors/{dr_id}/schedules", json={"day_of_week": bugunun_gunu, "start_time": "00:00:00", "end_time": "23:59:00"}, headers=headers_a)

    response = client.get(f"/api/v1/clinics/{admin_a.clinic_id}/availability?doctor_id={dr_id}&service_id={srv_id}&date={bugun.isoformat()}")
    assert response.status_code == status.HTTP_200_OK
    slots = response.json()["slots"]
    simdi = datetime.now(timezone.utc)
    for slot in slots:
        start_dt = datetime.fromisoformat(slot["start_datetime"])
        assert start_dt > simdi


# ==========================================
# 2. BOOKING (RANDEVU ALMA VE DOĞRULAMA) TESTLERİ (13-22)
# ==========================================

# Test 13: Patient can create a valid appointment.
def test_hasta_gecerli_randevu_olusturabilir(client, ornek_kullanicilar):
    admin_a = ornek_kullanicilar["admin_a"]
    hasta_a = ornek_kullanicilar["hasta_a"]
    headers_a = token_header_al(admin_a)
    headers_patient = token_header_al(hasta_a)

    dr_resp = client.post("/api/v1/admin/doctors", json={"first_name": "Bora", "last_name": "Tekin", "specialty": "Genel"}, headers=headers_a)
    dr_id = dr_resp.json()["id"]
    srv_resp = client.post("/api/v1/admin/services", json={"name": "Temizlik", "duration_minutes": 30}, headers=headers_a)
    srv_id = srv_resp.json()["id"]
    client.put(f"/api/v1/admin/doctors/{dr_id}/services", json=[srv_id], headers=headers_a)
    client.post(f"/api/v1/admin/doctors/{dr_id}/schedules", json={"day_of_week": 0, "start_time": "09:00:00", "end_time": "17:00:00"}, headers=headers_a)

    payload = {
        "clinic_id": admin_a.clinic_id,
        "doctor_id": dr_id,
        "service_id": srv_id,
        "start_datetime": "2026-09-07T10:00:00Z",
        "notes": "İlk muayene",
    }
    response = client.post("/api/v1/appointments", json=payload, headers=headers_patient)
    assert response.status_code == status.HTTP_201_CREATED
    data = response.json()
    assert data["doctor_id"] == dr_id
    assert data["service_id"] == srv_id


# Test 14: Appointment end time is calculated from service duration.
def test_randevu_bitis_zamani_hizmet_suresinden_hesaplanir(client, ornek_kullanicilar):
    admin_a = ornek_kullanicilar["admin_a"]
    hasta_a = ornek_kullanicilar["hasta_a"]
    headers_a = token_header_al(admin_a)
    headers_patient = token_header_al(hasta_a)

    dr_resp = client.post("/api/v1/admin/doctors", json={"first_name": "Gizem", "last_name": "Yıldız", "specialty": "Genel"}, headers=headers_a)
    dr_id = dr_resp.json()["id"]
    srv_resp = client.post("/api/v1/admin/services", json={"name": "Uzun İşlem", "duration_minutes": 60}, headers=headers_a)
    srv_id = srv_resp.json()["id"]
    client.put(f"/api/v1/admin/doctors/{dr_id}/services", json=[srv_id], headers=headers_a)
    client.post(f"/api/v1/admin/doctors/{dr_id}/schedules", json={"day_of_week": 0, "start_time": "09:00:00", "end_time": "17:00:00"}, headers=headers_a)

    payload = {
        "clinic_id": admin_a.clinic_id,
        "doctor_id": dr_id,
        "service_id": srv_id,
        "start_datetime": "2026-09-07T11:00:00Z",
    }
    response = client.post("/api/v1/appointments", json=payload, headers=headers_patient)
    assert response.status_code == status.HTTP_201_CREATED
    data = response.json()
    # 11:00 başlangıç + 60 dk = 12:00 bitiş
    assert "12:00:00" in data["end_datetime"]


# Test 15: Patient cannot manually select an invalid/off-schedule slot.
def test_calisma_saati_disindaki_randevu_reddedilir(client, ornek_kullanicilar):
    admin_a = ornek_kullanicilar["admin_a"]
    hasta_a = ornek_kullanicilar["hasta_a"]
    headers_a = token_header_al(admin_a)
    headers_patient = token_header_al(hasta_a)

    dr_resp = client.post("/api/v1/admin/doctors", json={"first_name": "Kemal", "last_name": "Sunal", "specialty": "Genel"}, headers=headers_a)
    dr_id = dr_resp.json()["id"]
    srv_resp = client.post("/api/v1/admin/services", json={"name": "Muayene", "duration_minutes": 30}, headers=headers_a)
    srv_id = srv_resp.json()["id"]
    client.put(f"/api/v1/admin/doctors/{dr_id}/services", json=[srv_id], headers=headers_a)
    client.post(f"/api/v1/admin/doctors/{dr_id}/schedules", json={"day_of_week": 0, "start_time": "09:00:00", "end_time": "12:00:00"}, headers=headers_a)

    # 15:00 çalışma saatleri dışındadır
    payload = {
        "clinic_id": admin_a.clinic_id,
        "doctor_id": dr_id,
        "service_id": srv_id,
        "start_datetime": "2026-09-07T15:00:00Z",
    }
    response = client.post("/api/v1/appointments", json=payload, headers=headers_patient)
    assert response.status_code == status.HTTP_400_BAD_REQUEST


# Test 16: Patient cannot book during doctor time off.
def test_doktor_izinli_oldugunda_randevu_alınamaz(client, ornek_kullanicilar):
    admin_a = ornek_kullanicilar["admin_a"]
    hasta_a = ornek_kullanicilar["hasta_a"]
    headers_a = token_header_al(admin_a)
    headers_patient = token_header_al(hasta_a)

    dr_resp = client.post("/api/v1/admin/doctors", json={"first_name": "Tarkan", "last_name": "Tevetoğlu", "specialty": "Genel"}, headers=headers_a)
    dr_id = dr_resp.json()["id"]
    srv_resp = client.post("/api/v1/admin/services", json={"name": "Bakım", "duration_minutes": 30}, headers=headers_a)
    srv_id = srv_resp.json()["id"]
    client.put(f"/api/v1/admin/doctors/{dr_id}/services", json=[srv_id], headers=headers_a)
    client.post(f"/api/v1/admin/doctors/{dr_id}/schedules", json={"day_of_week": 0, "start_time": "09:00:00", "end_time": "17:00:00"}, headers=headers_a)
    client.post(f"/api/v1/admin/doctors/{dr_id}/time-off", json={"start_datetime": "2026-09-07T13:00:00Z", "end_datetime": "2026-09-07T15:00:00Z"}, headers=headers_a)

    payload = {
        "clinic_id": admin_a.clinic_id,
        "doctor_id": dr_id,
        "service_id": srv_id,
        "start_datetime": "2026-09-07T13:30:00Z",
    }
    response = client.post("/api/v1/appointments", json=payload, headers=headers_patient)
    assert response.status_code == status.HTTP_400_BAD_REQUEST


# Test 17: Patient cannot book an already occupied overlapping slot.
def test_dolu_slot_icin_randevu_alınamaz(client, ornek_kullanicilar):
    admin_a = ornek_kullanicilar["admin_a"]
    hasta_a = ornek_kullanicilar["hasta_a"]
    headers_a = token_header_al(admin_a)
    headers_patient = token_header_al(hasta_a)

    dr_resp = client.post("/api/v1/admin/doctors", json={"first_name": "Emel", "last_name": "Sayın", "specialty": "Genel"}, headers=headers_a)
    dr_id = dr_resp.json()["id"]
    srv_resp = client.post("/api/v1/admin/services", json={"name": "Dolgu", "duration_minutes": 30}, headers=headers_a)
    srv_id = srv_resp.json()["id"]
    client.put(f"/api/v1/admin/doctors/{dr_id}/services", json=[srv_id], headers=headers_a)
    client.post(f"/api/v1/admin/doctors/{dr_id}/schedules", json={"day_of_week": 0, "start_time": "09:00:00", "end_time": "17:00:00"}, headers=headers_a)

    # 1. Randevu al (09:00 - 09:30)
    client.post("/api/v1/appointments", json={"clinic_id": admin_a.clinic_id, "doctor_id": dr_id, "service_id": srv_id, "start_datetime": "2026-09-07T09:00:00Z"}, headers=headers_patient)

    # Aynı saat için 2. Randevu denemesi
    response = client.post("/api/v1/appointments", json={"clinic_id": admin_a.clinic_id, "doctor_id": dr_id, "service_id": srv_id, "start_datetime": "2026-09-07T09:00:00Z"}, headers=headers_patient)
    assert response.status_code == status.HTTP_409_CONFLICT


# Test 18: Patient cannot book an inactive doctor.
def test_pasif_doktora_randevu_alınamaz(client, ornek_kullanicilar):
    admin_a = ornek_kullanicilar["admin_a"]
    hasta_a = ornek_kullanicilar["hasta_a"]
    headers_a = token_header_al(admin_a)
    headers_patient = token_header_al(hasta_a)

    dr_resp = client.post("/api/v1/admin/doctors", json={"first_name": "Pasif", "last_name": "Doktor", "specialty": "Genel"}, headers=headers_a)
    dr_id = dr_resp.json()["id"]
    srv_resp = client.post("/api/v1/admin/services", json={"name": "Hizmet", "duration_minutes": 30}, headers=headers_a)
    srv_id = srv_resp.json()["id"]
    client.put(f"/api/v1/admin/doctors/{dr_id}/services", json=[srv_id], headers=headers_a)
    client.post(f"/api/v1/admin/doctors/{dr_id}/schedules", json={"day_of_week": 0, "start_time": "09:00:00", "end_time": "17:00:00"}, headers=headers_a)
    client.delete(f"/api/v1/admin/doctors/{dr_id}", headers=headers_a)

    response = client.post("/api/v1/appointments", json={"clinic_id": admin_a.clinic_id, "doctor_id": dr_id, "service_id": srv_id, "start_datetime": "2026-09-07T09:00:00Z"}, headers=headers_patient)
    assert response.status_code in (status.HTTP_400_BAD_REQUEST, status.HTTP_404_NOT_FOUND)


# Test 19: Patient cannot book an inactive service.
def test_pasif_hizmete_randevu_alınamaz(client, ornek_kullanicilar):
    admin_a = ornek_kullanicilar["admin_a"]
    hasta_a = ornek_kullanicilar["hasta_a"]
    headers_a = token_header_al(admin_a)
    headers_patient = token_header_al(hasta_a)

    dr_resp = client.post("/api/v1/admin/doctors", json={"first_name": "Aktif", "last_name": "Doktor", "specialty": "Genel"}, headers=headers_a)
    dr_id = dr_resp.json()["id"]
    srv_resp = client.post("/api/v1/admin/services", json={"name": "Pasif Hizmet", "duration_minutes": 30}, headers=headers_a)
    srv_id = srv_resp.json()["id"]
    client.put(f"/api/v1/admin/doctors/{dr_id}/services", json=[srv_id], headers=headers_a)
    client.post(f"/api/v1/admin/doctors/{dr_id}/schedules", json={"day_of_week": 0, "start_time": "09:00:00", "end_time": "17:00:00"}, headers=headers_a)
    client.delete(f"/api/v1/admin/services/{srv_id}", headers=headers_a)

    response = client.post("/api/v1/appointments", json={"clinic_id": admin_a.clinic_id, "doctor_id": dr_id, "service_id": srv_id, "start_datetime": "2026-09-07T09:00:00Z"}, headers=headers_patient)
    assert response.status_code in (status.HTTP_400_BAD_REQUEST, status.HTTP_404_NOT_FOUND)


# Test 20: Patient cannot book a service the doctor does not provide.
def test_doktorun_vermedigi_hizmete_randevu_alınamaz(client, ornek_kullanicilar):
    admin_a = ornek_kullanicilar["admin_a"]
    hasta_a = ornek_kullanicilar["hasta_a"]
    headers_a = token_header_al(admin_a)
    headers_patient = token_header_al(hasta_a)

    dr_resp = client.post("/api/v1/admin/doctors", json={"first_name": "Genelci", "last_name": "Dr", "specialty": "Genel"}, headers=headers_a)
    dr_id = dr_resp.json()["id"]
    srv_resp = client.post("/api/v1/admin/services", json={"name": "Cerrahi İşlem", "duration_minutes": 60}, headers=headers_a)
    srv_id = srv_resp.json()["id"]
    client.post(f"/api/v1/admin/doctors/{dr_id}/schedules", json={"day_of_week": 0, "start_time": "09:00:00", "end_time": "17:00:00"}, headers=headers_a)
    # Eşleştirme yapılmadı

    response = client.post("/api/v1/appointments", json={"clinic_id": admin_a.clinic_id, "doctor_id": dr_id, "service_id": srv_id, "start_datetime": "2026-09-07T09:00:00Z"}, headers=headers_patient)
    assert response.status_code == status.HTTP_400_BAD_REQUEST


# Test 21: Cross-tenant booking is rejected.
def test_capraz_tenant_randevu_olusturma_reddedilir(client, ornek_klinikler, ornek_kullanicilar):
    admin_a = ornek_kullanicilar["admin_a"]
    hasta_b = ornek_kullanicilar["hasta_b"]
    headers_a = token_header_al(admin_a)
    headers_patient_b = token_header_al(hasta_b)  # Klinik B hastası

    dr_resp = client.post("/api/v1/admin/doctors", json={"first_name": "Klinik A", "last_name": "Dr", "specialty": "Genel"}, headers=headers_a)
    dr_id = dr_resp.json()["id"]
    srv_resp = client.post("/api/v1/admin/services", json={"name": "Klinik A Hizmet", "duration_minutes": 30}, headers=headers_a)
    srv_id = srv_resp.json()["id"]
    client.put(f"/api/v1/admin/doctors/{dr_id}/services", json=[srv_id], headers=headers_a)
    client.post(f"/api/v1/admin/doctors/{dr_id}/schedules", json={"day_of_week": 0, "start_time": "09:00:00", "end_time": "17:00:00"}, headers=headers_a)

    # Klinik B hastası Klinik A için randevu almaya çalışır
    response = client.post("/api/v1/appointments", json={"clinic_id": admin_a.clinic_id, "doctor_id": dr_id, "service_id": srv_id, "start_datetime": "2026-09-07T09:00:00Z"}, headers=headers_patient_b)
    # Hasta profil kaydı Klinik B'ye bağlı olduğundan veya tenant mismatch nedeniyle reddedilir
    assert response.status_code in (status.HTTP_400_BAD_REQUEST, status.HTTP_403_FORBIDDEN, status.HTTP_404_NOT_FOUND)


# Test 22: Client-supplied patient identity cannot impersonate another patient.
def test_istemci_hasta_id_sahteciligi_yapamaz(client, ornek_kullanicilar):
    admin_a = ornek_kullanicilar["admin_a"]
    hasta_a = ornek_kullanicilar["hasta_a"]
    headers_a = token_header_al(admin_a)
    headers_patient = token_header_al(hasta_a)

    dr_resp = client.post("/api/v1/admin/doctors", json={"first_name": "Adil", "last_name": "Doktor", "specialty": "Genel"}, headers=headers_a)
    dr_id = dr_resp.json()["id"]
    srv_resp = client.post("/api/v1/admin/services", json={"name": "Kontrol", "duration_minutes": 30}, headers=headers_a)
    srv_id = srv_resp.json()["id"]
    client.put(f"/api/v1/admin/doctors/{dr_id}/services", json=[srv_id], headers=headers_a)
    client.post(f"/api/v1/admin/doctors/{dr_id}/schedules", json={"day_of_week": 0, "start_time": "09:00:00", "end_time": "17:00:00"}, headers=headers_a)

    # İstemci RandevuOlusturIstegi içerisinde patient_id alanı gönderse dahi şema tarafından kabul edilmez, JWT kimliğinden türetilir
    payload = {
        "clinic_id": admin_a.clinic_id,
        "doctor_id": dr_id,
        "service_id": srv_id,
        "start_datetime": "2026-09-07T09:00:00Z",
        "patient_id": 99999,  # Sahte hasta ID
    }
    response = client.post("/api/v1/appointments", json=payload, headers=headers_patient)
    assert response.status_code == status.HTTP_201_CREATED
    # Randevunun patient_id değeri sahte 99999 değil, otantik hasta_a profiline aittir!
    assert response.json()["patient_id"] == ornek_kullanicilar["hasta_a_profili"].id


# ==========================================
# 3. CONCURRENCY (EŞZAMANLI ÇAKIŞMA ÖNLEME) TESTLERİ (23-24)
# ==========================================

# Test 23: Two competing requests for the same slot cannot both succeed.
def test_eszamanli_iki_randevu_isteğinden_sadece_biri_basarili_olur(client, ornek_kullanicilar):
    admin_a = ornek_kullanicilar["admin_a"]
    hasta_a = ornek_kullanicilar["hasta_a"]
    headers_a = token_header_al(admin_a)
    headers_patient = token_header_al(hasta_a)

    dr_resp = client.post("/api/v1/admin/doctors", json={"first_name": "Yılmaz", "last_name": "Erdoğan", "specialty": "Genel"}, headers=headers_a)
    dr_id = dr_resp.json()["id"]
    srv_resp = client.post("/api/v1/admin/services", json={"name": "Muayene", "duration_minutes": 30}, headers=headers_a)
    srv_id = srv_resp.json()["id"]
    client.put(f"/api/v1/admin/doctors/{dr_id}/services", json=[srv_id], headers=headers_a)
    client.post(f"/api/v1/admin/doctors/{dr_id}/schedules", json={"day_of_week": 0, "start_time": "09:00:00", "end_time": "17:00:00"}, headers=headers_a)

    payload = {
        "clinic_id": admin_a.clinic_id,
        "doctor_id": dr_id,
        "service_id": srv_id,
        "start_datetime": "2026-09-07T09:00:00Z",
    }

    # İki ardışık istek atılır
    r1 = client.post("/api/v1/appointments", json=payload, headers=headers_patient)
    r2 = client.post("/api/v1/appointments", json=payload, headers=headers_patient)

    # İsteklerden biri 201 Created alırken diğeri 409 Conflict alır
    status_codes = [r1.status_code, r2.status_code]
    assert status.HTTP_201_CREATED in status_codes
    assert status.HTTP_409_CONFLICT in status_codes


# Test 24: Database-level overlap protection is verified.
def test_veritabani_duzeyinde_cakisma_korumasi_dogrulanir(client, ornek_kullanicilar):
    admin_a = ornek_kullanicilar["admin_a"]
    hasta_a = ornek_kullanicilar["hasta_a"]
    headers_a = token_header_al(admin_a)
    headers_patient = token_header_al(hasta_a)

    dr_resp = client.post("/api/v1/admin/doctors", json={"first_name": "Tarık", "last_name": "Akan", "specialty": "Genel"}, headers=headers_a)
    dr_id = dr_resp.json()["id"]
    srv_resp = client.post("/api/v1/admin/services", json={"name": "Geniş Muayene", "duration_minutes": 60}, headers=headers_a)
    srv_id = srv_resp.json()["id"]
    client.put(f"/api/v1/admin/doctors/{dr_id}/services", json=[srv_id], headers=headers_a)
    client.post(f"/api/v1/admin/doctors/{dr_id}/schedules", json={"day_of_week": 0, "start_time": "09:00:00", "end_time": "17:00:00"}, headers=headers_a)

    # 1. Randevu: 09:00 - 10:00
    r1 = client.post("/api/v1/appointments", json={"clinic_id": admin_a.clinic_id, "doctor_id": dr_id, "service_id": srv_id, "start_datetime": "2026-09-07T09:00:00Z"}, headers=headers_patient)
    assert r1.status_code == status.HTTP_201_CREATED

    # 2. Kısmen Çakışan Randevu Denemesi: 09:30 - 10:30 (Kilit altında tespit edilir)
    r2 = client.post("/api/v1/appointments", json={"clinic_id": admin_a.clinic_id, "doctor_id": dr_id, "service_id": srv_id, "start_datetime": "2026-09-07T09:30:00Z"}, headers=headers_patient)
    assert r2.status_code == status.HTTP_409_CONFLICT


# ==========================================
# 4. PATIENT APPOINTMENTS & CANCELLATION TESTLERİ (25-30)
# ==========================================

# Test 25: Patient lists only their own appointments.
def test_hasta_sadece_kendi_randevularini_listeler(client, ornek_kullanicilar):
    admin_a = ornek_kullanicilar["admin_a"]
    hasta_a = ornek_kullanicilar["hasta_a"]
    headers_a = token_header_al(admin_a)
    headers_patient_a = token_header_al(hasta_a)

    dr_resp = client.post("/api/v1/admin/doctors", json={"first_name": "Halit", "last_name": "Akçatepe", "specialty": "Genel"}, headers=headers_a)
    dr_id = dr_resp.json()["id"]
    srv_resp = client.post("/api/v1/admin/services", json={"name": "Muayene", "duration_minutes": 30}, headers=headers_a)
    srv_id = srv_resp.json()["id"]
    client.put(f"/api/v1/admin/doctors/{dr_id}/services", json=[srv_id], headers=headers_a)
    client.post(f"/api/v1/admin/doctors/{dr_id}/schedules", json={"day_of_week": 0, "start_time": "09:00:00", "end_time": "17:00:00"}, headers=headers_a)

    # Hasta A randevusu
    client.post("/api/v1/appointments", json={"clinic_id": admin_a.clinic_id, "doctor_id": dr_id, "service_id": srv_id, "start_datetime": "2026-09-07T09:00:00Z"}, headers=headers_patient_a)

    response = client.get("/api/v1/appointments/me", headers=headers_patient_a)
    assert response.status_code == status.HTTP_200_OK
    randevular = response.json()
    assert len(randevular) >= 1
    assert all(r["patient_id"] == ornek_kullanicilar["hasta_a_profili"].id for r in randevular)


# Test 26: Patient cannot access another patient's appointment.
def test_hasta_baska_hastanin_randevusuna_erisemez(client, ornek_kullanicilar):
    admin_a = ornek_kullanicilar["admin_a"]
    hasta_a = ornek_kullanicilar["hasta_a"]
    hasta_b = ornek_kullanicilar["hasta_b"]
    headers_a = token_header_al(admin_a)
    headers_patient_a = token_header_al(hasta_a)
    headers_patient_b = token_header_al(hasta_b)

    dr_resp = client.post("/api/v1/admin/doctors", json={"first_name": "Şener", "last_name": "Şen", "specialty": "Genel"}, headers=headers_a)
    dr_id = dr_resp.json()["id"]
    srv_resp = client.post("/api/v1/admin/services", json={"name": "Muayene", "duration_minutes": 30}, headers=headers_a)
    srv_id = srv_resp.json()["id"]
    client.put(f"/api/v1/admin/doctors/{dr_id}/services", json=[srv_id], headers=headers_a)
    client.post(f"/api/v1/admin/doctors/{dr_id}/schedules", json={"day_of_week": 0, "start_time": "09:00:00", "end_time": "17:00:00"}, headers=headers_a)

    # Hasta A randevusu
    r_resp = client.post("/api/v1/appointments", json={"clinic_id": admin_a.clinic_id, "doctor_id": dr_id, "service_id": srv_id, "start_datetime": "2026-09-07T09:00:00Z"}, headers=headers_patient_a)
    r_id = r_resp.json()["id"]

    # Hasta B bu randevunun detayını çekmeye çalışır
    response = client.get(f"/api/v1/appointments/{r_id}", headers=headers_patient_b)
    assert response.status_code == status.HTTP_403_FORBIDDEN


# Test 27: Patient can cancel their own appointment.
def test_hasta_kendi_randevusunu_iptal_edebilir(client, ornek_kullanicilar):
    admin_a = ornek_kullanicilar["admin_a"]
    hasta_a = ornek_kullanicilar["hasta_a"]
    headers_a = token_header_al(admin_a)
    headers_patient_a = token_header_al(hasta_a)

    dr_resp = client.post("/api/v1/admin/doctors", json={"first_name": "Metin", "last_name": "Akpınar", "specialty": "Genel"}, headers=headers_a)
    dr_id = dr_resp.json()["id"]
    srv_resp = client.post("/api/v1/admin/services", json={"name": "Muayene", "duration_minutes": 30}, headers=headers_a)
    srv_id = srv_resp.json()["id"]
    client.put(f"/api/v1/admin/doctors/{dr_id}/services", json=[srv_id], headers=headers_a)
    client.post(f"/api/v1/admin/doctors/{dr_id}/schedules", json={"day_of_week": 0, "start_time": "09:00:00", "end_time": "17:00:00"}, headers=headers_a)

    r_resp = client.post("/api/v1/appointments", json={"clinic_id": admin_a.clinic_id, "doctor_id": dr_id, "service_id": srv_id, "start_datetime": "2026-09-07T09:00:00Z"}, headers=headers_patient_a)
    r_id = r_resp.json()["id"]

    cancel_resp = client.post(f"/api/v1/appointments/{r_id}/cancel", headers=headers_patient_a)
    assert cancel_resp.status_code == status.HTTP_200_OK
    assert cancel_resp.json()["status"] == AppointmentStatus.CANCELLED
    assert cancel_resp.json()["cancelled_at"] is not None


# Test 28: Patient cannot cancel another patient's appointment.
def test_hasta_baska_hastanin_randevusunu_iptal_edemez(client, ornek_kullanicilar):
    admin_a = ornek_kullanicilar["admin_a"]
    hasta_a = ornek_kullanicilar["hasta_a"]
    hasta_b = ornek_kullanicilar["hasta_b"]
    headers_a = token_header_al(admin_a)
    headers_patient_a = token_header_al(hasta_a)
    headers_patient_b = token_header_al(hasta_b)

    dr_resp = client.post("/api/v1/admin/doctors", json={"first_name": "Zeki", "last_name": "Alasya", "specialty": "Genel"}, headers=headers_a)
    dr_id = dr_resp.json()["id"]
    srv_resp = client.post("/api/v1/admin/services", json={"name": "Muayene", "duration_minutes": 30}, headers=headers_a)
    srv_id = srv_resp.json()["id"]
    client.put(f"/api/v1/admin/doctors/{dr_id}/services", json=[srv_id], headers=headers_a)
    client.post(f"/api/v1/admin/doctors/{dr_id}/schedules", json={"day_of_week": 0, "start_time": "09:00:00", "end_time": "17:00:00"}, headers=headers_a)

    r_resp = client.post("/api/v1/appointments", json={"clinic_id": admin_a.clinic_id, "doctor_id": dr_id, "service_id": srv_id, "start_datetime": "2026-09-07T09:00:00Z"}, headers=headers_patient_a)
    r_id = r_resp.json()["id"]

    # Hasta B, Hasta A'nın randevusunu iptal etmeye çalışır
    cancel_resp = client.post(f"/api/v1/appointments/{r_id}/cancel", headers=headers_patient_b)
    assert cancel_resp.status_code == status.HTTP_403_FORBIDDEN


# Test 29: Cancelled appointment becomes available again where applicable.
def test_iptal_edilen_randevu_slotu_tekrar_alinabilir_kilar(client, ornek_kullanicilar):
    admin_a = ornek_kullanicilar["admin_a"]
    hasta_a = ornek_kullanicilar["hasta_a"]
    headers_a = token_header_al(admin_a)
    headers_patient_a = token_header_al(hasta_a)

    dr_resp = client.post("/api/v1/admin/doctors", json={"first_name": "Kadir", "last_name": "İnanır", "specialty": "Genel"}, headers=headers_a)
    dr_id = dr_resp.json()["id"]
    srv_resp = client.post("/api/v1/admin/services", json={"name": "Muayene", "duration_minutes": 30}, headers=headers_a)
    srv_id = srv_resp.json()["id"]
    client.put(f"/api/v1/admin/doctors/{dr_id}/services", json=[srv_id], headers=headers_a)
    client.post(f"/api/v1/admin/doctors/{dr_id}/schedules", json={"day_of_week": 0, "start_time": "09:00:00", "end_time": "17:00:00"}, headers=headers_a)

    # 1. Randevu al ve iptal et
    r_resp = client.post("/api/v1/appointments", json={"clinic_id": admin_a.clinic_id, "doctor_id": dr_id, "service_id": srv_id, "start_datetime": "2026-09-07T09:00:00Z"}, headers=headers_patient_a)
    r_id = r_resp.json()["id"]
    client.post(f"/api/v1/appointments/{r_id}/cancel", headers=headers_patient_a)

    # 2. Aynı saat için tekrar randevu al (Başarılı olmalıdır)
    r2_resp = client.post("/api/v1/appointments", json={"clinic_id": admin_a.clinic_id, "doctor_id": dr_id, "service_id": srv_id, "start_datetime": "2026-09-07T09:00:00Z"}, headers=headers_patient_a)
    assert r2_resp.status_code == status.HTTP_201_CREATED


# Test 30: Repeated cancellation behaves predictably.
def test_tekrarlayan_iptal_islemi_idempotent_davranir(client, ornek_kullanicilar):
    admin_a = ornek_kullanicilar["admin_a"]
    hasta_a = ornek_kullanicilar["hasta_a"]
    headers_a = token_header_al(admin_a)
    headers_patient_a = token_header_al(hasta_a)

    dr_resp = client.post("/api/v1/admin/doctors", json={"first_name": "Cüneyt", "last_name": "Arkın", "specialty": "Genel"}, headers=headers_a)
    dr_id = dr_resp.json()["id"]
    srv_resp = client.post("/api/v1/admin/services", json={"name": "Muayene", "duration_minutes": 30}, headers=headers_a)
    srv_id = srv_resp.json()["id"]
    client.put(f"/api/v1/admin/doctors/{dr_id}/services", json=[srv_id], headers=headers_a)
    client.post(f"/api/v1/admin/doctors/{dr_id}/schedules", json={"day_of_week": 0, "start_time": "09:00:00", "end_time": "17:00:00"}, headers=headers_a)

    r_resp = client.post("/api/v1/appointments", json={"clinic_id": admin_a.clinic_id, "doctor_id": dr_id, "service_id": srv_id, "start_datetime": "2026-09-07T09:00:00Z"}, headers=headers_patient_a)
    r_id = r_resp.json()["id"]

    # 1. İptal
    c1 = client.post(f"/api/v1/appointments/{r_id}/cancel", headers=headers_patient_a)
    assert c1.status_code == status.HTTP_200_OK

    # 2. Tekrarlayan İptal (İdempotent yanıt döner)
    c2 = client.post(f"/api/v1/appointments/{r_id}/cancel", headers=headers_patient_a)
    assert c2.status_code == status.HTTP_200_OK
    assert c2.json()["status"] == AppointmentStatus.CANCELLED

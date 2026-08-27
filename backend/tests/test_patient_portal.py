"""
Hasta Portalı API, Doktor/Hizmet/Uygunluk, Bildirim İdempotentliği ve Çakışma Testleri.
"""

from datetime import date, datetime, timedelta, timezone
from fastapi import status
from app.core.security import erisim_tokeni_olustur
from app.models.user import UserRole
from app.models.doctor import Doctor
from app.models.service import Service
from app.models.schedule import DoctorSchedule
from app.models.notification import Notification


# 1. GET /api/v1/patients/me returns authenticated patient profile
def test_hasta_kendi_profilini_getirebilir(client, ornek_kullanicilar):
    hasta_a = ornek_kullanicilar["hasta_a"]
    token = erisim_tokeni_olustur(veri={"sub": str(hasta_a.id), "role": hasta_a.role.value})
    headers = {"Authorization": f"Bearer {token}"}

    response = client.get("/api/v1/patients/me", headers=headers)
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["first_name"] == "Ali"
    assert data["last_name"] == "Can"
    assert data["user_id"] == hasta_a.id


# 2. PATCH /api/v1/patients/me updates profile info safely
def test_hasta_kendi_profilini_guncelleyebilir(client, ornek_kullanicilar):
    hasta_a = ornek_kullanicilar["hasta_a"]
    token = erisim_tokeni_olustur(veri={"sub": str(hasta_a.id), "role": hasta_a.role.value})
    headers = {"Authorization": f"Bearer {token}"}

    payload = {
        "first_name": "Ali Can",
        "phone": "05339990011"
    }
    response = client.patch("/api/v1/patients/me", json=payload, headers=headers)
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["first_name"] == "Ali Can"
    assert data["phone"] == "05339990011"


# 3. GET /api/v1/patients/me/doctors & /services returns active doctors & services for own clinic
def test_hasta_kendi_doktorlarini_ve_hizmetlerini_listeler(client, ornek_kullanicilar):
    hasta_a = ornek_kullanicilar["hasta_a"]
    token = erisim_tokeni_olustur(veri={"sub": str(hasta_a.id), "role": hasta_a.role.value})
    headers = {"Authorization": f"Bearer {token}"}

    docs_resp = client.get("/api/v1/patients/me/doctors", headers=headers)
    assert docs_resp.status_code == status.HTTP_200_OK
    assert isinstance(docs_resp.json(), list)

    servs_resp = client.get("/api/v1/patients/me/services", headers=headers)
    assert servs_resp.status_code == status.HTTP_200_OK
    assert isinstance(servs_resp.json(), list)


# 4. GET /api/v1/patients/me/availability calculates slots for patient clinic
def test_hasta_kendi_klinik_randevu_musaitligini_hesaplayabilir(client, test_db, ornek_kullanicilar, ornek_klinikler):
    hasta_a = ornek_kullanicilar["hasta_a"]
    klinik_a = ornek_klinikler["klinik_a"]

    doktor_a = Doctor(clinic_id=klinik_a.id, first_name="Mehmet", last_name="Öz", specialty="Ortodonti", is_active=True)
    hizmet_a = Service(clinic_id=klinik_a.id, name="Tel Tedavisi", duration_minutes=30, is_active=True)
    doktor_a.services.append(hizmet_a)
    test_db.add_all([doktor_a, hizmet_a])
    test_db.commit()

    token = erisim_tokeni_olustur(veri={"sub": str(hasta_a.id), "role": hasta_a.role.value})
    headers = {"Authorization": f"Bearer {token}"}

    today_str = date.today().isoformat()
    resp = client.get(
        f"/api/v1/patients/me/availability?doctor_id={doktor_a.id}&service_id={hizmet_a.id}&date={today_str}",
        headers=headers,
    )
    assert resp.status_code == status.HTTP_200_OK
    data = resp.json()
    assert "slots" in data
    assert isinstance(data["slots"], list)


# 5. Patient cannot query availability for doctor of another clinic
def test_hasta_baska_klinigin_doktoruna_musaitlik_sorgulayamaz(client, test_db, ornek_kullanicilar, ornek_klinikler):
    hasta_a = ornek_kullanicilar["hasta_a"]
    klinik_a = ornek_klinikler["klinik_a"]
    klinik_b = ornek_klinikler["klinik_b"]

    doktor_b = Doctor(clinic_id=klinik_b.id, first_name="Selin", last_name="Yılmaz", specialty="Diş Hekimi", is_active=True)
    hizmet_a = Service(clinic_id=klinik_a.id, name="Muayene", duration_minutes=30, is_active=True)
    test_db.add_all([doktor_b, hizmet_a])
    test_db.commit()

    token = erisim_tokeni_olustur(veri={"sub": str(hasta_a.id), "role": hasta_a.role.value})
    headers = {"Authorization": f"Bearer {token}"}

    today_str = date.today().isoformat()
    resp = client.get(
        f"/api/v1/patients/me/availability?doctor_id={doktor_b.id}&service_id={hizmet_a.id}&date={today_str}",
        headers=headers,
    )
    assert resp.status_code == status.HTTP_400_BAD_REQUEST


# 6. Notification event key regression test: sequential appointment creation works without constraint error
def test_ardisik_randevu_olusturma_bildirim_ve_id_cakismasi_olmadan_basarilidir(client, test_db, ornek_kullanicilar, ornek_klinikler):
    hasta_a = ornek_kullanicilar["hasta_a"]
    klinik_a = ornek_klinikler["klinik_a"]

    doktor_a = Doctor(clinic_id=klinik_a.id, first_name="Kemal", last_name="Ak", specialty="Çene Cerrahisi", is_active=True)
    hizmet_a = Service(clinic_id=klinik_a.id, name="Çekim", duration_minutes=30, is_active=True)
    doktor_a.services.append(hizmet_a)
    test_db.add_all([doktor_a, hizmet_a])
    test_db.commit()

    # Doktor için çalışma saatleri ekle
    for g in range(7):
        sch = DoctorSchedule(clinic_id=klinik_a.id, doctor_id=doktor_a.id, day_of_week=g, start_time=datetime.strptime("08:00", "%H:%M").time(), end_time=datetime.strptime("18:00", "%H:%M").time(), is_active=True)
        test_db.add(sch)
    test_db.commit()

    token = erisim_tokeni_olustur(veri={"sub": str(hasta_a.id), "role": hasta_a.role.value})
    headers = {"Authorization": f"Bearer {token}"}

    gecerli_tarih = (datetime.now(timezone.utc) + timedelta(days=5)).replace(hour=10, minute=0, second=0, microsecond=0).isoformat()
    gecerli_tarih2 = (datetime.now(timezone.utc) + timedelta(days=5)).replace(hour=11, minute=0, second=0, microsecond=0).isoformat()

    # Randevu 1 oluştur
    resp1 = client.post(
        "/api/v1/appointments",
        json={"doctor_id": doktor_a.id, "service_id": hizmet_a.id, "start_datetime": gecerli_tarih},
        headers=headers,
    )
    assert resp1.status_code == status.HTTP_201_CREATED

    # Randevu 2 oluştur (Aynı klinikte ardışık 2. randevu)
    resp2 = client.post(
        "/api/v1/appointments",
        json={"doctor_id": doktor_a.id, "service_id": hizmet_a.id, "start_datetime": gecerli_tarih2},
        headers=headers,
    )
    assert resp2.status_code == status.HTTP_201_CREATED

    # İki randevunun da veritabanında varlığı ve bildirimlerin oluşturulduğu doğrulanır
    r1_id = resp1.json()["id"]
    r2_id = resp2.json()["id"]
    notifs = test_db.query(Notification).filter(Notification.clinic_id == klinik_a.id).all()
    assert len(notifs) >= 2
    event_keys = [n.event_key for n in notifs]
    assert f"appointment:{r1_id}:created" in event_keys
    assert f"appointment:{r2_id}:created" in event_keys


# 7. GET /api/v1/appointments/me lists patient own appointments
def test_hasta_kendi_randevularini_listeler(client, ornek_kullanicilar):
    hasta_a = ornek_kullanicilar["hasta_a"]
    token = erisim_tokeni_olustur(veri={"sub": str(hasta_a.id), "role": hasta_a.role.value})
    headers = {"Authorization": f"Bearer {token}"}

    response = client.get("/api/v1/appointments/me", headers=headers)
    assert response.status_code == status.HTTP_200_OK
    assert isinstance(response.json(), list)


# 8. Patient A cannot access Patient B's appointment detail
def test_hasta_baskasinin_randevu_detayina_erisemez(client, test_db, ornek_kullanicilar, ornek_klinikler):
    hasta_a = ornek_kullanicilar["hasta_a"]
    hasta_b = ornek_kullanicilar["hasta_b"]
    hasta_b_profili = ornek_kullanicilar["hasta_b_profili"]
    klinik_b = ornek_klinikler["klinik_b"]

    from app.models.appointment import Appointment, AppointmentStatus

    randevu_b = Appointment(
        clinic_id=klinik_b.id,
        patient_id=hasta_b_profili.id,
        doctor_id=1,
        service_id=1,
        start_datetime=datetime.now(timezone.utc) + timedelta(days=2),
        end_datetime=datetime.now(timezone.utc) + timedelta(days=2, hours=1),
        status=AppointmentStatus.PENDING,
    )
    test_db.add(randevu_b)
    test_db.commit()
    test_db.refresh(randevu_b)

    token_a = erisim_tokeni_olustur(veri={"sub": str(hasta_a.id), "role": hasta_a.role.value})
    headers_a = {"Authorization": f"Bearer {token_a}"}

    response = client.get(f"/api/v1/appointments/{randevu_b.id}", headers=headers_a)
    assert response.status_code == status.HTTP_403_FORBIDDEN


# 9. PATIENT role cannot access ADMIN endpoints
def test_hasta_admin_uc_noktalarina_erisemez(client, ornek_kullanicilar):
    hasta_a = ornek_kullanicilar["hasta_a"]
    token = erisim_tokeni_olustur(veri={"sub": str(hasta_a.id), "role": hasta_a.role.value})
    headers = {"Authorization": f"Bearer {token}"}

    # Attempt admin dashboard stats
    resp1 = client.get("/api/v1/admin/dashboard", headers=headers)
    assert resp1.status_code == status.HTTP_403_FORBIDDEN

    # Attempt admin audit logs
    resp2 = client.get("/api/v1/admin/audit-logs", headers=headers)
    assert resp2.status_code == status.HTTP_403_FORBIDDEN


# 10. Communication preferences GET and PATCH
def test_hasta_iletisim_tercihlerini_yonetebilir(client, ornek_kullanicilar):
    hasta_a = ornek_kullanicilar["hasta_a"]
    token = erisim_tokeni_olustur(veri={"sub": str(hasta_a.id), "role": hasta_a.role.value})
    headers = {"Authorization": f"Bearer {token}"}

    # Fetch preferences
    get_resp = client.get("/api/v1/patients/me/preferences", headers=headers)
    assert get_resp.status_code == status.HTTP_200_OK
    pref_data = get_resp.json()
    assert "email_enabled" in pref_data

    # Update preferences
    patch_resp = client.patch(
        "/api/v1/patients/me/preferences",
        json={"sms_enabled": False, "email_enabled": True},
        headers=headers,
    )
    assert patch_resp.status_code == status.HTTP_200_OK
    updated_data = patch_resp.json()
    assert updated_data["sms_enabled"] is False
    assert updated_data["email_enabled"] is True

"""
Hasta Portalı API ve Güvenlik/İzolasyon Testleri.
"""

from fastapi import status
from app.core.security import erisim_tokeni_olustur
from app.models.user import UserRole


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


# 3. GET /api/v1/appointments/me lists patient own appointments
def test_hasta_kendi_randevularini_listeler(client, ornek_kullanicilar):
    hasta_a = ornek_kullanicilar["hasta_a"]
    token = erisim_tokeni_olustur(veri={"sub": str(hasta_a.id), "role": hasta_a.role.value})
    headers = {"Authorization": f"Bearer {token}"}

    response = client.get("/api/v1/appointments/me", headers=headers)
    assert response.status_code == status.HTTP_200_OK
    assert isinstance(response.json(), list)


# 4. Patient A cannot access Patient B's appointment detail
def test_hasta_baskasinin_randevu_detayina_erisemez(client, test_db, ornek_kullanicilar, ornek_klinikler):
    hasta_a = ornek_kullanicilar["hasta_a"]
    hasta_b = ornek_kullanicilar["hasta_b"]
    hasta_b_profili = ornek_kullanicilar["hasta_b_profili"]
    klinik_b = ornek_klinikler["klinik_b"]

    from app.models.appointment import Appointment, AppointmentStatus
    from datetime import datetime, timedelta

    randevu_b = Appointment(
        clinic_id=klinik_b.id,
        patient_id=hasta_b_profili.id,
        doctor_id=1,
        service_id=1,
        start_datetime=datetime.now() + timedelta(days=2),
        end_datetime=datetime.now() + timedelta(days=2, hours=1),
        status=AppointmentStatus.PENDING,
    )
    test_db.add(randevu_b)
    test_db.commit()
    test_db.refresh(randevu_b)

    token_a = erisim_tokeni_olustur(veri={"sub": str(hasta_a.id), "role": hasta_a.role.value})
    headers_a = {"Authorization": f"Bearer {token_a}"}

    response = client.get(f"/api/v1/appointments/{randevu_b.id}", headers=headers_a)
    assert response.status_code == status.HTTP_403_FORBIDDEN


# 5. PATIENT role cannot access ADMIN endpoints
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


# 6. Communication preferences GET and PATCH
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

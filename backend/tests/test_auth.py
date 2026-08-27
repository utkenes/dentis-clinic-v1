"""
Kimlik Doğrulama, Yetkilendirme ve Tenant İzolasyonu Testleri.

Bu modül Phase 3 kapsamındaki 11 zorunlu güvenlik ve iş mantığı test senaryosunu kapsar:
1. Patient registration succeeds.
2. Duplicate email registration is rejected.
3. Correct login succeeds.
4. Incorrect password fails.
5. Invalid token fails.
6. Expired token fails.
7. /auth/me returns the authenticated user.
8. PATIENT cannot use STAFF/ADMIN authorization.
9. STAFF cannot use ADMIN authorization.
10. Clinic A user cannot access Clinic B protected data.
11. Patient A cannot access Patient B private data.
"""

from fastapi import status
from app.core.security import erisim_tokeni_olustur
from app.api.deps import (
    mevcut_personel_getir,
    mevcut_admin_getir,
    klinik_erisimini_dogrula,
    hasta_erisimini_dogrula,
)
from app.models.user import UserRole


# Test 1: Patient registration succeeds.
def test_hasta_kaydi_basarili(client, ornek_klinikler):
    klinik_a = ornek_klinikler["klinik_a"]
    payload = {
        "first_name": "Mehmet",
        "last_name": "Öztürk",
        "phone": "05331112233",
        "email": "mehmet@example.com",
        "password": "GuvenliSifre123!",
        "clinic_code": klinik_a.registration_code,
    }
    response = client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == status.HTTP_201_CREATED
    data = response.json()
    assert data["email"] == "mehmet@example.com"
    assert data["role"] == UserRole.PATIENT
    assert "password_hash" not in data


# Test 2: Duplicate email registration is rejected.
def test_tekrar_eden_eposta_kaydi_reddedilir(client, ornek_klinikler, ornek_kullanicilar):
    klinik_a = ornek_klinikler["klinik_a"]
    hasta_a = ornek_kullanicilar["hasta_a"]
    payload = {
        "first_name": "Farkli",
        "last_name": "Isim",
        "phone": "05339998877",
        "email": hasta_a.email,  # Zaten kayıtlı e-posta
        "password": "YeniSifre123!",
        "clinic_code": klinik_a.registration_code,
    }
    response = client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert "zaten kayıtlı" in response.json()["detail"]



# Test 3: Correct login succeeds.
def test_dogru_giris_basarili(client, ornek_kullanicilar):
    hasta_a = ornek_kullanicilar["hasta_a"]
    payload = {
        "email": hasta_a.email,
        "password": "Sifre123!",
    }
    response = client.post("/api/v1/auth/login", json=payload)
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"


# Test 4: Incorrect password fails.
def test_yanlis_sifre_girisi_basarisiz(client, ornek_kullanicilar):
    hasta_a = ornek_kullanicilar["hasta_a"]
    payload = {
        "email": hasta_a.email,
        "password": "YanlisSifre456!",
    }
    response = client.post("/api/v1/auth/login", json=payload)
    assert response.status_code == status.HTTP_401_UNAUTHORIZED


# Test 5: Invalid token fails.
def test_gecersiz_token_basarisiz(client):
    headers = {"Authorization": "Bearer GECERSIZ_TOKEN_STRING"}
    response = client.get("/api/v1/auth/me", headers=headers)
    assert response.status_code == status.HTTP_401_UNAUTHORIZED


# Test 6: Expired token fails.
def test_suresi_dolmus_token_basarisiz(client, ornek_kullanicilar):
    hasta_a = ornek_kullanicilar["hasta_a"]
    # Süresi dolmuş token oluşturulur (-10 dakika)
    gecmis_token = erisim_tokeni_olustur(
        veri={"sub": str(hasta_a.id), "role": hasta_a.role.value}, suresi_dakika=-10
    )
    headers = {"Authorization": f"Bearer {gecmis_token}"}
    response = client.get("/api/v1/auth/me", headers=headers)
    assert response.status_code == status.HTTP_401_UNAUTHORIZED


# Test 7: /auth/me returns the authenticated user.
def test_auth_me_mevcut_kullaniciyi_doner(client, ornek_kullanicilar):
    hasta_a = ornek_kullanicilar["hasta_a"]
    token = erisim_tokeni_olustur(veri={"sub": str(hasta_a.id), "role": hasta_a.role.value})
    headers = {"Authorization": f"Bearer {token}"}
    response = client.get("/api/v1/auth/me", headers=headers)
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["id"] == hasta_a.id
    assert data["email"] == hasta_a.email
    assert data["patient_profile"]["first_name"] == "Ali"


# Test 8: PATIENT cannot use STAFF/ADMIN authorization.
def test_hasta_personel_admin_yetkisini_kullanamaz(ornek_kullanicilar):
    hasta_a = ornek_kullanicilar["hasta_a"]
    try:
        mevcut_personel_getir(mevcut_kullanici=hasta_a)
        assert False, "PATIENT kullanıcısı personel yetki denetiminden geçmemeliydi."
    except Exception as exc:
        assert exc.status_code == status.HTTP_403_FORBIDDEN


# Test 9: STAFF cannot use ADMIN authorization.
def test_personel_admin_yetkisini_kullanamaz(ornek_kullanicilar):
    staff_a = ornek_kullanicilar["staff_a"]
    try:
        mevcut_admin_getir(mevcut_kullanici=staff_a)
        assert False, "STAFF kullanıcısı admin yetki denetiminden geçmemeliydi."
    except Exception as exc:
        assert exc.status_code == status.HTTP_403_FORBIDDEN


# Test 10: Clinic A user cannot access Clinic B protected data.
def test_klinik_a_kullanicisi_klinik_b_verisine_erisemez(ornek_klinikler, ornek_kullanicilar):
    hasta_a = ornek_kullanicilar["hasta_a"]  # Klinik A kullanıcısı
    klinik_b = ornek_klinikler["klinik_b"]
    try:
        klinik_erisimini_dogrula(hedef_klinik_id=klinik_b.id, mevcut_kullanici=hasta_a)
        assert False, "Klinik A kullanıcısı Klinik B verisine erişememeliydi."
    except Exception as exc:
        assert exc.status_code == status.HTTP_403_FORBIDDEN


# Test 11: Patient A cannot access Patient B private data.
def test_hasta_a_hasta_b_ozel_verisine_erisemez(test_db, ornek_kullanicilar):
    hasta_a_user = ornek_kullanicilar["hasta_a"]
    hasta_b_profili = ornek_kullanicilar["hasta_b_profili"]

    try:
        hasta_erisimini_dogrula(
            hedef_hasta_id=hasta_b_profili.id,
            db=test_db,
            mevcut_kullanici=hasta_a_user,
        )
        assert False, "Hasta A, Hasta B'nin özel profiline erişememeliydi."
    except Exception as exc:
        assert exc.status_code == status.HTTP_403_FORBIDDEN

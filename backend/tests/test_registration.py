"""
Yeni Kayıt Akışı, Rol Seçimi ve Korumalı Kayıt Testleri.
"""

from fastapi import status
from app.models.user import UserRole, User
from app.core.config import settings
from app.core.security import sifre_dogrula


# 1. PATIENT registration succeeds with valid clinic_code
def test_hasta_kaydi_gecerli_klinik_kodu_ile_basarili(client, ornek_klinikler):
    klinik_a = ornek_klinikler["klinik_a"]
    payload = {
        "first_name": "Canan",
        "last_name": "Kaya",
        "email": "canan.kaya@example.com",
        "password": "StrongPassword123!",
        "role": "PATIENT",
        "clinic_code": klinik_a.registration_code,
    }
    response = client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == status.HTTP_201_CREATED
    data = response.json()
    assert data["email"] == "canan.kaya@example.com"
    assert data["role"] == UserRole.PATIENT
    assert data["clinic_id"] == klinik_a.id


# 2. STAFF registration succeeds with valid clinic_code and staff_registration_id
def test_personel_kaydi_gecerli_kodlar_ile_basarili(client, ornek_klinikler):
    klinik_a = ornek_klinikler["klinik_a"]
    payload = {
        "first_name": "Bülent",
        "last_name": "Ersoy",
        "email": "bulent.personel@example.com",
        "password": "StrongPassword123!",
        "role": "STAFF",
        "clinic_code": klinik_a.registration_code,
        "staff_registration_id": settings.STAFF_REGISTRATION_ID,
    }
    response = client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == status.HTTP_201_CREATED
    data = response.json()
    assert data["email"] == "bulent.personel@example.com"
    assert data["role"] == UserRole.STAFF
    assert data["clinic_id"] == klinik_a.id


# 3. STAFF registration with invalid staff_registration_id fails
def test_personel_kaydi_hatali_kod_ile_reddedilir(client, ornek_klinikler):
    klinik_a = ornek_klinikler["klinik_a"]
    payload = {
        "first_name": "Bülent",
        "last_name": "Ersoy",
        "email": "bulent.personel2@example.com",
        "password": "StrongPassword123!",
        "role": "STAFF",
        "clinic_code": klinik_a.registration_code,
        "staff_registration_id": "WRONG_STAFF_SECRET",
    }
    response = client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == status.HTTP_403_FORBIDDEN


# 4. ADMIN registration with correct clinic_code + correct admin_registration_id succeeds
def test_admin_kaydi_gecerli_kodlar_ile_basarili(client, ornek_klinikler):
    klinik_b = ornek_klinikler["klinik_b"]
    payload = {
        "first_name": "Zeynep",
        "last_name": "Şahin",
        "email": "zeynep.admin@example.com",
        "password": "StrongPassword123!",
        "role": "ADMIN",
        "clinic_code": klinik_b.registration_code,
        "admin_registration_id": settings.ADMIN_REGISTRATION_ID,
    }
    response = client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == status.HTTP_201_CREATED
    data = response.json()
    assert data["email"] == "zeynep.admin@example.com"
    assert data["role"] == UserRole.ADMIN
    assert data["clinic_id"] == klinik_b.id


# 5. ADMIN registration without admin_registration_id fails
def test_admin_kaydi_kodsuz_reddedilir(client, ornek_klinikler):
    klinik_a = ornek_klinikler["klinik_a"]
    payload = {
        "first_name": "Zeynep",
        "last_name": "Şahin",
        "email": "zeynep.admin2@example.com",
        "password": "StrongPassword123!",
        "role": "ADMIN",
        "clinic_code": klinik_a.registration_code,
        "admin_registration_id": None,
    }
    response = client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == status.HTTP_403_FORBIDDEN


# 6. ADMIN registration with incorrect admin_registration_id fails
def test_admin_kaydi_yanlis_kodla_reddedilir(client, ornek_klinikler):
    klinik_a = ornek_klinikler["klinik_a"]
    payload = {
        "first_name": "Zeynep",
        "last_name": "Şahin",
        "email": "zeynep.admin3@example.com",
        "password": "StrongPassword123!",
        "role": "ADMIN",
        "clinic_code": klinik_a.registration_code,
        "admin_registration_id": "INVALID_SECRET_KEY",
    }
    response = client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == status.HTTP_403_FORBIDDEN


# 7. Registration with invalid clinic_code fails
def test_gecersiz_klinik_kodu_reddedilir(client):
    payload = {
        "first_name": "Ali",
        "last_name": "Veli",
        "email": "ali.veli@example.com",
        "password": "StrongPassword123!",
        "role": "PATIENT",
        "clinic_code": "NON_EXISTENT_CLINIC_CODE",
    }
    response = client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == status.HTTP_400_BAD_REQUEST


# 8. Numeric clinic_id parameter cannot bypass clinic_code resolution
def test_numeric_clinic_id_parametre_tahrifati_engellenir(client, ornek_klinikler, test_db):
    klinik_a = ornek_klinikler["klinik_a"]
    klinik_b = ornek_klinikler["klinik_b"]
    payload = {
        "first_name": "Emin",
        "last_name": "Deniz",
        "email": "emin@example.com",
        "password": "StrongPassword123!",
        "role": "PATIENT",
        "clinic_code": klinik_a.registration_code,
        "clinic_id": klinik_b.id,  # Tahrifat girişimi (Klinik B id'si veriliyor ama Klinik A kodu var)
    }
    response = client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == status.HTTP_201_CREATED
    data = response.json()
    # Atanan clinic_id mutlaka sunucu tarafında çözümlenen Klinik A olmalıdır
    assert data["clinic_id"] == klinik_a.id


# 9. Password is saved hashed in database
def test_sifre_hashlenerek_saklanir(client, test_db, ornek_klinikler):
    klinik_a = ornek_klinikler["klinik_a"]
    raw_password = "MySuperSecretPassword123!"
    payload = {
        "first_name": "Gizem",
        "last_name": "Aydın",
        "email": "gizem@example.com",
        "password": raw_password,
        "role": "PATIENT",
        "clinic_code": klinik_a.registration_code,
    }
    response = client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == status.HTTP_201_CREATED

    user_in_db = test_db.query(User).filter(User.email == "gizem@example.com").first()
    assert user_in_db is not None
    assert user_in_db.password_hash != raw_password
    assert sifre_dogrula(raw_password, user_in_db.password_hash)


# 10. Newly registered user can log in
def test_yeni_kayitli_kullanici_giris_yapabilir(client, ornek_klinikler):
    klinik_a = ornek_klinikler["klinik_a"]
    reg_payload = {
        "first_name": "Murat",
        "last_name": "Ateş",
        "email": "murat@example.com",
        "password": "Password123!",
        "role": "PATIENT",
        "clinic_code": klinik_a.registration_code,
    }
    reg_resp = client.post("/api/v1/auth/register", json=reg_payload)
    assert reg_resp.status_code == status.HTTP_201_CREATED

    login_payload = {
        "email": "murat@example.com",
        "password": "Password123!",
    }
    login_resp = client.post("/api/v1/auth/login", json=login_payload)
    assert login_resp.status_code == status.HTTP_200_OK
    assert "access_token" in login_resp.json()

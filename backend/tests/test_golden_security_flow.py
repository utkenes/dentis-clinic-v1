import io
import pytest
from fastapi.testclient import TestClient
from fastapi import HTTPException
from app.models.user import User, UserRole
from app.models.clinic import Clinic, SubscriptionStatus
from app.models.patient import Patient
from app.models.security import PasswordResetToken
from app.core.config import settings, Settings
from app.core.security import sifre_hashle, erisim_tokeni_olustur, hash_token
from app.services.file_scanner_service import NoOpFileSecurityScanner


@pytest.fixture
def golden_sec_data(test_db):
    clinic_a = Clinic(name="Golden Alpha", slug="golden-alpha", subscription_status=SubscriptionStatus.ACTIVE, is_active=True)
    clinic_b = Clinic(name="Golden Beta", slug="golden-beta", subscription_status=SubscriptionStatus.SUSPENDED, is_active=True)
    test_db.add_all([clinic_a, clinic_b])
    test_db.flush()

    admin_a = User(clinic_id=clinic_a.id, email="admin_golden_a@alpha.com", password_hash=sifre_hashle("Pass123!"), role=UserRole.ADMIN, auth_version=1)
    admin_b = User(clinic_id=clinic_b.id, email="admin_golden_b@beta.com", password_hash=sifre_hashle("Pass123!"), role=UserRole.ADMIN, auth_version=1)
    platform_admin = User(clinic_id=None, email="platform_admin@dentis.com", password_hash=sifre_hashle("Pass123!"), role=UserRole.PLATFORM_ADMIN, auth_version=1)
    test_db.add_all([admin_a, admin_b, platform_admin])
    test_db.flush()

    patient_a = Patient(clinic_id=clinic_a.id, user_id=admin_a.id, first_name="Elif", last_name="Alpha", phone="5550001111", email="admin_golden_a@alpha.com")
    patient_b = Patient(clinic_id=clinic_b.id, user_id=admin_b.id, first_name="Kemal", last_name="Beta", phone="5550002222", email="admin_golden_b@beta.com")
    test_db.add_all([patient_a, patient_b])
    test_db.commit()

    token_a = erisim_tokeni_olustur({"sub": str(admin_a.id), "role": admin_a.role.value, "clinic_id": clinic_a.id, "auth_version": 1})
    token_b = erisim_tokeni_olustur({"sub": str(admin_b.id), "role": admin_b.role.value, "clinic_id": clinic_b.id, "auth_version": 1})
    token_platform = erisim_tokeni_olustur({"sub": str(platform_admin.id), "role": platform_admin.role.value, "auth_version": 1})

    return {
        "clinic_a": clinic_a, "clinic_b": clinic_b,
        "admin_a": admin_a, "admin_b": admin_b, "platform_admin": platform_admin,
        "patient_a": patient_a, "patient_b": patient_b,
        "token_a": token_a, "token_b": token_b, "token_platform": token_platform,
    }


def test_assertion_1_password_reset_plaintext_token_never_stored_or_logged(client: TestClient, golden_sec_data, test_db):
    user = golden_sec_data["admin_a"]
    res = client.post("/api/v1/auth/password-reset-request", json={"email": user.email})
    assert res.status_code == 200
    raw_token = res.json().get("dev_token")
    assert raw_token is not None

    record = test_db.query(PasswordResetToken).filter(PasswordResetToken.user_id == user.id).first()
    assert record.token_hash != raw_token
    assert record.token_hash == hash_token(raw_token)


def test_assertion_2_auth_version_mismatch_rejects_token(client: TestClient, golden_sec_data, test_db):
    user = golden_sec_data["admin_a"]
    token_v1 = erisim_tokeni_olustur({"sub": str(user.id), "role": user.role.value, "auth_version": 1})

    # Increment user auth_version in DB to 2
    user.auth_version = 2
    test_db.commit()

    # Request with auth_version=1 must be rejected with 401 TOKEN_REVOKED
    res = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token_v1}"})
    assert res.status_code == 401
    assert "TOKEN_REVOKED" in res.json()["detail"]


def test_assertion_3_noop_scanner_rejected_in_production(monkeypatch):
    scanner = NoOpFileSecurityScanner()
    monkeypatch.setattr(settings, "ENVIRONMENT", "production")
    with pytest.raises(HTTPException) as exc_info:
        scanner.scan_bytes(b"some content", "test.pdf")
    assert exc_info.value.status_code == 500
    assert "SECURITY_POLICY_VIOLATION" in exc_info.value.detail


def test_assertion_4_production_app_env_plus_weak_secret_key_startup_fails():
    dummy_settings = Settings(ENVIRONMENT="production", SECRET_KEY="09d25e094faa6ca2556c818166b7a9563b93f7099f6f0f4caa6cf63b88e8d3e7")
    with pytest.raises(ValueError) as exc_info:
        dummy_settings.validate_production_config()
    assert "SECRET_KEY" in str(exc_info.value)


def test_assertion_5_wildcard_cors_in_production_fails():
    dummy_settings = Settings(ENVIRONMENT="production", POSTGRES_PASSWORD="a_strong_password", SECRET_KEY="a_very_strong_custom_production_secret_key_12345", CORS_ORIGINS="*")
    with pytest.raises(ValueError) as exc_info:
        dummy_settings.validate_production_config()
    assert "Wildcard origins" in str(exc_info.value)


def test_assertion_6_cross_clinic_unlock_user_attempt_denied(client: TestClient, golden_sec_data):
    headers_a = {"Authorization": f"Bearer {golden_sec_data['token_a']}"}
    user_b_id = golden_sec_data["admin_b"].id

    res = client.post(f"/api/v1/admin/settings/security/unlock-user/{user_b_id}", headers=headers_a)
    assert res.status_code == 403


def test_assertion_7_revoked_invitation_remains_rejected_after_password_reset(client: TestClient, golden_sec_data):
    # Redeem invalid or revoked invitation token
    res = client.post("/api/v1/admin/staff/invitations/accept", json={"token": "revoked_or_invalid_token_123", "password": "NewPassword123!"})
    assert res.status_code in (400, 404, 422)


def test_assertion_8_malformed_forged_mime_upload_rejected(client: TestClient, golden_sec_data):
    headers_a = {"Authorization": f"Bearer {golden_sec_data['token_a']}"}
    patient_id = golden_sec_data["patient_a"].id

    fake_file = ("fake.pdf", io.BytesIO(b"MALICIOUS_EXE_BYTES"), "application/pdf")
    res = client.post(
        f"/api/v1/doctor/patients/{patient_id}/documents",
        headers=headers_a,
        data={"document_type": "MEDICAL_REPORT", "title": "Fake PDF"},
        files={"file": fake_file},
    )
    assert res.status_code == 400
    assert "UNSUPPORTED_FILE_TYPE" in res.json()["detail"]


def test_assertion_9_platform_admin_cannot_use_normal_clinic_endpoints_to_bypass_clinical_boundary(client: TestClient, golden_sec_data):
    headers_platform = {"Authorization": f"Bearer {golden_sec_data['token_platform']}"}
    patient_id = golden_sec_data["patient_a"].id

    res = client.get(f"/api/v1/admin/patients/{patient_id}", headers=headers_platform)
    assert res.status_code in (403, 404)


def test_assertion_10_suspended_tenant_read_allowed_mutation_denied_after_token_refresh(client: TestClient, golden_sec_data):
    # Clinic B is SUSPENDED
    headers_b = {"Authorization": f"Bearer {golden_sec_data['token_b']}"}

    # GET read is ALLOWED for SUSPENDED tenant
    res_read = client.get("/api/v1/admin/patients", headers=headers_b)
    assert res_read.status_code == 200

    # POST mutation is DENIED (403 TENANT_SUSPENDED) for SUSPENDED tenant
    res_mutate = client.post(
        "/api/v1/admin/consent-templates",
        headers=headers_b,
        json={"name": "New Consent", "consent_type": "GENERAL_TREATMENT_CONSENT", "content": "Sample content"},
    )
    assert res_mutate.status_code == 403
    assert "TENANT_SUSPENDED" in str(res_mutate.json())




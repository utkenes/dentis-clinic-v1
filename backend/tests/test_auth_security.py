import pytest
from fastapi.testclient import TestClient
from app.models.user import User, UserRole
from app.models.clinic import Clinic
from app.core.security import sifre_hashle, erisim_tokeni_olustur, hash_token
from app.models.security import PasswordResetToken


@pytest.fixture
def auth_security_data(test_db):
    clinic = Clinic(name="Auth Sec Clinic", slug="auth-sec-clinic", is_active=True)
    test_db.add(clinic)
    test_db.flush()

    user = User(
        clinic_id=clinic.id,
        email="lockout_user@test.com",
        password_hash=sifre_hashle("CorrectPass123!"),
        role=UserRole.ADMIN,
        is_active=True,
        auth_version=1,
    )
    test_db.add(user)
    test_db.commit()
    return {"clinic": clinic, "user": user}


def test_email_normalization_and_generic_auth_error(client: TestClient, auth_security_data):
    # Test uppercase & padded email works cleanly
    res_valid = client.post("/api/v1/auth/login", json={"email": "  LOCKOUT_USER@TEST.COM  ", "password": "CorrectPass123!"})
    assert res_valid.status_code == 200
    assert "access_token" in res_valid.json()

    # Test unknown email returns generic INVALID_CREDENTIALS error
    res_unknown = client.post("/api/v1/auth/login", json={"email": "nonexistent_email@test.com", "password": "WrongPassword"})
    assert res_unknown.status_code == 401
    assert "INVALID_CREDENTIALS" in res_unknown.json()["detail"] or "INVALID_CREDENTIALS" in res_unknown.json()["code"]


def test_brute_force_account_lockout_and_unlock(client: TestClient, auth_security_data, test_db):
    user_email = auth_security_data["user"].email

    # 5 failed login attempts
    for i in range(5):
        res = client.post("/api/v1/auth/login", json={"email": user_email, "password": f"WrongPass_{i}"})
        assert res.status_code in (401, 403)

    # 6th attempt should be blocked with ACCOUNT_TEMPORARILY_LOCKED (403)
    res_locked = client.post("/api/v1/auth/login", json={"email": user_email, "password": "CorrectPass123!"})
    assert res_locked.status_code == 403
    assert "ACCOUNT_TEMPORARILY_LOCKED" in res_locked.json()["detail"]

    # Manual unlock via admin service/db
    u = test_db.query(User).filter(User.id == auth_security_data["user"].id).first()
    u.failed_login_count = 0
    u.locked_until = None
    test_db.commit()

    # Successful login after unlock
    res_after_unlock = client.post("/api/v1/auth/login", json={"email": user_email, "password": "CorrectPass123!"})
    assert res_after_unlock.status_code == 200


def test_password_reset_and_session_revocation_via_auth_version(client: TestClient, auth_security_data, test_db):
    user = auth_security_data["user"]
    old_token = erisim_tokeni_olustur({"sub": str(user.id), "role": user.role.value, "auth_version": user.auth_version})

    # Old token works fine initially
    res_me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {old_token}"})
    assert res_me.status_code == 200

    # Request password reset
    res_req = client.post("/api/v1/auth/password-reset-request", json={"email": user.email})
    assert res_req.status_code == 200
    dev_token = res_req.json().get("dev_token")
    assert dev_token is not None

    # Verify plaintext token is NOT stored in DB (only token_hash is stored)
    token_record = test_db.query(PasswordResetToken).filter(PasswordResetToken.user_id == user.id).first()
    assert token_record.token_hash != dev_token
    assert token_record.token_hash == hash_token(dev_token)

    # Confirm password reset
    res_confirm = client.post("/api/v1/auth/password-reset-confirm", json={"token": dev_token, "new_password": "BrandNewPassword123!"})
    assert res_confirm.status_code == 200

    # Old token with auth_version=1 must be REJECTED (401 TOKEN_REVOKED)
    res_old_rejected = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {old_token}"})
    assert res_old_rejected.status_code == 401
    assert "TOKEN_REVOKED" in res_old_rejected.json()["detail"]

    # Login with new password succeeds and receives new auth_version
    res_new_login = client.post("/api/v1/auth/login", json={"email": user.email, "password": "BrandNewPassword123!"})
    assert res_new_login.status_code == 200

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.user import User, UserRole
from app.core.security import sifre_hashle, erisim_tokeni_olustur


def test_admin_staff_management_workflow(client: TestClient, test_db: Session):
    db = test_db
    """
    Admin personel ekleme, listeleme, duruma müdahale (deactivate/reactivate) ve şifre sıfırlama testi.
    """
    # 1. Admin Kullanıcı
    admin_user = db.query(User).filter(User.role == UserRole.ADMIN).first()
    if not admin_user:
        admin_user = User(
            clinic_id=1,
            email="test_admin_staff_mgt@baldental.com",
            password_hash=sifre_hashle("AdminPass123!"),
            role=UserRole.ADMIN,
            is_active=True,
        )
        db.add(admin_user)
        db.commit()
        db.refresh(admin_user)

    admin_token = erisim_tokeni_olustur({"sub": str(admin_user.id), "role": admin_user.role.value, "clinic_id": admin_user.clinic_id})
    headers = {"Authorization": f"Bearer {admin_token}"}

    # 2. POST /api/v1/admin/users/staff (Yeni Personel Hesabı Oluştur)
    new_staff_payload = {
        "first_name": "Canan",
        "last_name": "Resepsiyon",
        "email": "canan_staff_test@baldental.com",
        "password": "StaffSecretPass123!",
    }
    resp = client.post("/api/v1/admin/users/staff", json=new_staff_payload, headers=headers)
    assert resp.status_code == 201, resp.text
    created_staff = resp.json()
    assert created_staff["email"] == "canan_staff_test@baldental.com"
    assert created_staff["role"] == "STAFF"
    staff_id = created_staff["id"]

    # 3. GET /api/v1/admin/users/staff (Listele)
    resp_list = client.get("/api/v1/admin/users/staff", headers=headers)
    assert resp_list.status_code == 200
    staff_emails = [s["email"] for s in resp_list.json()]
    assert "canan_staff_test@baldental.com" in staff_emails

    # 4. PATCH /api/v1/admin/users/staff/{id}/status (Deaktife Et)
    resp_status = client.patch(f"/api/v1/admin/users/staff/{staff_id}/status", json={"is_active": False}, headers=headers)
    assert resp_status.status_code == 200
    assert resp_status.json()["is_active"] is False

    # 5. POST /api/v1/admin/users/staff/{id}/reset-password (Şifre Sıfırla)
    resp_reset = client.post(f"/api/v1/admin/users/staff/{staff_id}/reset-password", json={"new_password": "NewStaffPass456!"}, headers=headers)
    assert resp_reset.status_code == 200
    # Açık şifre dönmemeli
    assert "NewStaffPass456!" not in resp_reset.text

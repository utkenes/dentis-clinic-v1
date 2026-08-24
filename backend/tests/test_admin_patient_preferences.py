"""
Phase 10: Admin Patient Communication Preferences Endpoints Tests.
"""

from app.core.security import erisim_tokeni_olustur
from app.models.audit_log import AuditLog


def token_header_al(user):
    token = erisim_tokeni_olustur(veri={"sub": str(user.id), "role": user.role.value, "clinic_id": user.clinic_id})
    return {"Authorization": f"Bearer {token}"}


def test_admin_get_patient_preferences_success(client, test_db, ornek_kullanicilar):
    """
    1. Test: Klinik personeli/admin hastanın iletişim tercihlerini başarıyla getirmelidir.
    """
    admin = ornek_kullanicilar["admin_a"]
    hasta_prof = ornek_kullanicilar["hasta_a_profili"]
    headers = token_header_al(admin)

    response = client.get(f"/api/v1/admin/patients/{hasta_prof.id}/preferences", headers=headers)
    assert response.status_code == 200
    data = response.json()
    assert data["patient_id"] == hasta_prof.id
    assert data["clinic_id"] == admin.clinic_id
    assert data["email_enabled"] is True
    assert data["sms_enabled"] is True


def test_admin_update_patient_preferences_and_audit(client, test_db, ornek_kullanicilar):
    """
    2. Test: Klinik personeli/admin hastanın tercihlerini güncellemeli ve denetim izi (audit log) üretmelidir.
    """
    admin = ornek_kullanicilar["admin_a"]
    hasta_prof = ornek_kullanicilar["hasta_a_profili"]
    headers = token_header_al(admin)

    update_payload = {
        "email_enabled": False,
        "sms_enabled": True,
        "in_app_enabled": True,
        "appointment_reminders_enabled": False,
    }

    response = client.patch(
        f"/api/v1/admin/patients/{hasta_prof.id}/preferences",
        json=update_payload,
        headers=headers,
    )
    assert response.status_code == 200
    data = response.json()
    assert data["email_enabled"] is False
    assert data["appointment_reminders_enabled"] is False

    # Check Audit Log in database
    audit = test_db.query(AuditLog).filter(
        AuditLog.clinic_id == admin.clinic_id,
        AuditLog.action == "PATIENT_PREFERENCE_UPDATE",
    ).first()
    assert audit is not None
    assert audit.actor_user_id == admin.id
    assert audit.new_values["email_enabled"] is False

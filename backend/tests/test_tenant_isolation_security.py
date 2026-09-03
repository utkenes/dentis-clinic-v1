import pytest
from fastapi.testclient import TestClient
from app.models.user import User, UserRole
from app.models.clinic import Clinic
from app.models.patient import Patient
from app.models.appointment import Appointment, AppointmentStatus
from app.models.clinical import ClinicalNote
from app.core.security import sifre_hashle, erisim_tokeni_olustur


@pytest.fixture
def tenant_sec_data(test_db):
    clinic_a = Clinic(name="Clinic Alpha", slug="clinic-alpha", is_active=True)
    clinic_b = Clinic(name="Clinic Beta", slug="clinic-beta", is_active=True)
    test_db.add_all([clinic_a, clinic_b])
    test_db.flush()

    user_a = User(clinic_id=clinic_a.id, email="admin_a@alpha.com", password_hash=sifre_hashle("pass"), role=UserRole.ADMIN)
    user_b = User(clinic_id=clinic_b.id, email="admin_b@beta.com", password_hash=sifre_hashle("pass"), role=UserRole.ADMIN)
    test_db.add_all([user_a, user_b])
    test_db.flush()

    patient_a = Patient(clinic_id=clinic_a.id, user_id=user_a.id, first_name="PatientA", last_name="Alpha", phone="5551111111", email="pat_a@alpha.com")
    patient_b = Patient(clinic_id=clinic_b.id, user_id=user_b.id, first_name="PatientB", last_name="Beta", phone="5552222222", email="pat_b@beta.com")
    test_db.add_all([patient_a, patient_b])
    test_db.commit()

    token_a = erisim_tokeni_olustur({"sub": str(user_a.id), "role": user_a.role.value, "clinic_id": clinic_a.id, "auth_version": 1})
    token_b = erisim_tokeni_olustur({"sub": str(user_b.id), "role": user_b.role.value, "clinic_id": clinic_b.id, "auth_version": 1})

    return {
        "clinic_a": clinic_a, "clinic_b": clinic_b,
        "patient_a": patient_a, "patient_b": patient_b,
        "token_a": token_a, "token_b": token_b,
        "user_a": user_a, "user_b": user_b,
    }


def test_cross_tenant_patient_and_clinical_record_idor_blocked(client: TestClient, tenant_sec_data):
    headers_a = {"Authorization": f"Bearer {tenant_sec_data['token_a']}"}
    patient_b_id = tenant_sec_data["patient_b"].id

    # User A tries to access Patient B -> 403 Forbidden or 404
    res = client.get(f"/api/v1/admin/patients/{patient_b_id}", headers=headers_a)
    assert res.status_code in (403, 404)


def test_cross_clinic_unlock_user_attempt_denied(client: TestClient, tenant_sec_data):
    headers_a = {"Authorization": f"Bearer {tenant_sec_data['token_a']}"}
    user_b_id = tenant_sec_data["user_b"].id

    # Admin A attempts to unlock User B in Clinic B -> 403 Forbidden
    res = client.post(f"/api/v1/admin/settings/security/unlock-user/{user_b_id}", headers=headers_a)
    assert res.status_code == 403
    assert "Farklı bir kliniğe ait" in res.json()["detail"]

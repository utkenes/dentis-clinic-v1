import pytest
from fastapi.testclient import TestClient
from app.models.user import User, UserRole
from app.models.clinic import Clinic
from app.models.patient import Patient
from app.core.security import sifre_hashle, erisim_tokeni_olustur


@pytest.fixture
def platform_sec_data(test_db):
    clinic = Clinic(name="Platform Sec Clinic", slug="platform-sec-clinic", is_active=True)
    test_db.add(clinic)
    test_db.flush()

    platform_admin = User(clinic_id=None, email="platform_admin@dentis.com", password_hash=sifre_hashle("pass"), role=UserRole.PLATFORM_ADMIN)
    test_db.add(platform_admin)
    test_db.flush()

    patient_user = User(clinic_id=clinic.id, email="patient_sec@test.com", password_hash=sifre_hashle("pass"), role=UserRole.PATIENT)
    test_db.add(patient_user)
    test_db.flush()

    patient = Patient(clinic_id=clinic.id, user_id=patient_user.id, first_name="Secured", last_name="Patient", phone="5559998877", email="patient_sec@test.com")
    test_db.add(patient)
    test_db.commit()

    token_platform = erisim_tokeni_olustur({"sub": str(platform_admin.id), "role": platform_admin.role.value, "auth_version": 1})

    return {"clinic": clinic, "patient": patient, "token_platform": token_platform}


def test_platform_admin_cannot_access_patient_clinical_data(client: TestClient, platform_sec_data):
    headers_platform = {"Authorization": f"Bearer {platform_sec_data['token_platform']}"}
    patient_id = platform_sec_data["patient"].id

    # Platform admin attempts to access patient detail -> 403 Forbidden or 404
    res_pat = client.get(f"/api/v1/admin/patients/{patient_id}", headers=headers_platform)
    assert res_pat.status_code in (403, 404)

    # Platform admin attempts to view clinical documents -> 403 Forbidden or 404
    res_docs = client.get(f"/api/v1/documents/{patient_id}", headers=headers_platform)
    assert res_docs.status_code in (403, 404)


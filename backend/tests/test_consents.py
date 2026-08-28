import json
import pytest
from fastapi.testclient import TestClient
from app.models.user import User, UserRole
from app.models.clinic import Clinic
from app.models.patient import Patient
from app.core.security import sifre_hashle, erisim_tokeni_olustur


@pytest.fixture
def consent_test_data(test_db):
    clinic = Clinic(name="Consent Clinic", slug="consent-clinic", is_active=True)
    test_db.add(clinic)
    test_db.flush()

    admin_user = User(clinic_id=clinic.id, email="consent_admin@test.com", password_hash=sifre_hashle("pass"), role=UserRole.ADMIN)
    doc_user = User(clinic_id=clinic.id, email="consent_doc@test.com", password_hash=sifre_hashle("pass"), role=UserRole.DOCTOR)
    patient_user = User(clinic_id=clinic.id, email="consent_patient@test.com", password_hash=sifre_hashle("pass"), role=UserRole.PATIENT)
    other_patient_user = User(clinic_id=clinic.id, email="other_consent_patient@test.com", password_hash=sifre_hashle("pass"), role=UserRole.PATIENT)

    test_db.add_all([admin_user, doc_user, patient_user, other_patient_user])
    test_db.flush()

    patient = Patient(clinic_id=clinic.id, user_id=patient_user.id, first_name="Elif", last_name="Şahin", phone="5554443322", email="consent_patient@test.com")
    other_patient = Patient(clinic_id=clinic.id, user_id=other_patient_user.id, first_name="Kemal", last_name="Aydın", phone="5554443355", email="other_consent_patient@test.com")

    test_db.add_all([patient, other_patient])
    test_db.commit()

    token_admin = erisim_tokeni_olustur({"sub": str(admin_user.id)})
    token_doc = erisim_tokeni_olustur({"sub": str(doc_user.id)})
    token_patient = erisim_tokeni_olustur({"sub": str(patient_user.id)})
    token_other_patient = erisim_tokeni_olustur({"sub": str(other_patient_user.id)})

    return {
        "clinic": clinic,
        "patient": patient,
        "other_patient": other_patient,
        "token_admin": token_admin,
        "token_doc": token_doc,
        "token_patient": token_patient,
        "token_other_patient": token_other_patient,
        "patient_user": patient_user,
    }


def test_consent_template_creation_and_versioning(client: TestClient, consent_test_data):
    headers_admin = {"Authorization": f"Bearer {consent_test_data['token_admin']}"}

    # 1. Create Template
    data = {
        "name": "Diş Çekimi Onam Formu",
        "consent_type": "EXTRACTION_CONSENT",
        "content": "Diş çekimi işlemi riskleri ve komplikasyonları hakkında bilgilendirildim.",
    }
    res_create = client.post("/api/v1/admin/consent-templates", headers=headers_admin, json=data)
    assert res_create.status_code == 200
    tpl = res_create.json()
    assert tpl["version"] == 1

    # 2. Update Content -> Bumps Version to 2
    update_data = {"content": "Diş çekimi ve lokal anestezi riskleri hakkında bilgilendirildim."}
    res_update = client.patch(f"/api/v1/admin/consent-templates/{tpl['id']}", headers=headers_admin, json=update_data)
    assert res_update.status_code == 200
    assert res_update.json()["version"] == 2


def test_assign_consent_and_patient_response_with_metadata(client: TestClient, consent_test_data):
    headers_admin = {"Authorization": f"Bearer {consent_test_data['token_admin']}"}
    headers_doc = {"Authorization": f"Bearer {consent_test_data['token_doc']}"}
    headers_patient = {"Authorization": f"Bearer {consent_test_data['token_patient']}"}
    patient_id = consent_test_data["patient"].id

    # Create Template
    tpl_res = client.post(
        "/api/v1/admin/consent-templates",
        headers=headers_admin,
        json={"name": "Genel Tedavi Onamı", "consent_type": "GENERAL_TREATMENT_CONSENT", "content": "Klinik muayenesini onaylıyorum."},
    )
    tpl_id = tpl_res.json()["id"]

    # Doctor assigns template to patient
    assign_res = client.post(f"/api/v1/doctor/patients/{patient_id}/consents/assign", headers=headers_doc, json={"template_id": tpl_id})
    assert assign_res.status_code == 200
    consent_id = assign_res.json()["id"]
    assert assign_res.json()["status"] == "PENDING"

    # Patient lists pending consents
    p_list_res = client.get("/api/v1/patient/consents?status=PENDING", headers=headers_patient)
    assert p_list_res.status_code == 200
    assert any(c["id"] == consent_id for c in p_list_res.json())

    # Patient accepts consent form
    respond_data = {
        "action": "ACCEPT",
        "patient_name_snapshot": "Elif Şahin",
    }
    respond_res = client.post(
        f"/api/v1/patient/consents/{consent_id}/respond",
        headers={**headers_patient, "User-Agent": "PytestClient/1.0"},
        json=respond_data,
    )
    assert respond_res.status_code == 200
    res_json = respond_res.json()

    assert res_json["status"] == "ACCEPTED"
    assert res_json["accepted_at"] is not None
    assert res_json["accepted_by_user_id"] == consent_test_data["patient_user"].id
    assert res_json["decision_metadata"] is not None

    meta = json.loads(res_json["decision_metadata"])
    assert meta["action"] == "ACCEPT"
    assert meta["accepted_by_email"] == "consent_patient@test.com"

    # Immutability Check: Responding again to an accepted consent raises 409 Conflict
    re_respond = client.post(f"/api/v1/patient/consents/{consent_id}/respond", headers=headers_patient, json={"action": "DECLINE"})
    assert re_respond.status_code == 409


def test_patient_cannot_accept_another_patients_consent(client: TestClient, consent_test_data):
    headers_admin = {"Authorization": f"Bearer {consent_test_data['token_admin']}"}
    headers_doc = {"Authorization": f"Bearer {consent_test_data['token_doc']}"}
    headers_other_patient = {"Authorization": f"Bearer {consent_test_data['token_other_patient']}"}
    patient_id = consent_test_data["patient"].id

    tpl_res = client.post(
        "/api/v1/admin/consent-templates",
        headers=headers_admin,
        json={"name": "Kişisel Veri Onamı", "consent_type": "DATA_PRIVACY_CONSENT", "content": "KVKK metnini okudum."},
    )
    tpl_id = tpl_res.json()["id"]

    assign_res = client.post(f"/api/v1/doctor/patients/{patient_id}/consents/assign", headers=headers_doc, json={"template_id": tpl_id})
    consent_id = assign_res.json()["id"]

    # Other patient tries to respond to Elif's consent -> 403 Forbidden
    res_hack = client.post(f"/api/v1/patient/consents/{consent_id}/respond", headers=headers_other_patient, json={"action": "ACCEPT"})
    assert res_hack.status_code == 403

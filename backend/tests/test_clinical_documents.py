import io
import pytest
from fastapi.testclient import TestClient
from app.models.user import User, UserRole
from app.models.clinic import Clinic
from app.models.doctor import Doctor
from app.models.patient import Patient
from app.core.security import sifre_hashle, erisim_tokeni_olustur


@pytest.fixture
def doc_test_data(test_db):
    clinic_a = Clinic(name="Doc Clinic A", slug="doc-clinic-a", is_active=True)
    clinic_b = Clinic(name="Doc Clinic B", slug="doc-clinic-b", is_active=True)
    test_db.add_all([clinic_a, clinic_b])
    test_db.flush()

    patient_user = User(clinic_id=clinic_a.id, email="doc_patient@test.com", password_hash=sifre_hashle("pass"), role=UserRole.PATIENT)
    doc_user = User(clinic_id=clinic_a.id, email="doc_doctor@test.com", password_hash=sifre_hashle("pass"), role=UserRole.DOCTOR)
    clinic_b_patient_user = User(clinic_id=clinic_b.id, email="b_patient@test.com", password_hash=sifre_hashle("pass"), role=UserRole.PATIENT)

    test_db.add_all([patient_user, doc_user, clinic_b_patient_user])
    test_db.flush()

    doctor = Doctor(clinic_id=clinic_a.id, user_id=doc_user.id, first_name="Selin", last_name="Demir", specialty="Genel", is_active=True)
    patient = Patient(clinic_id=clinic_a.id, user_id=patient_user.id, first_name="Zeynep", last_name="Kaya", phone="5559998877", email="doc_patient@test.com")
    patient_b = Patient(clinic_id=clinic_b.id, user_id=clinic_b_patient_user.id, first_name="Ahmet", last_name="Ozturk", phone="5551112233", email="b_patient@test.com")

    test_db.add_all([doctor, patient, patient_b])
    test_db.commit()

    token_patient = erisim_tokeni_olustur({"sub": str(patient_user.id)})
    token_doc = erisim_tokeni_olustur({"sub": str(doc_user.id)})
    token_b_patient = erisim_tokeni_olustur({"sub": str(clinic_b_patient_user.id)})

    return {
        "clinic_a": clinic_a,
        "clinic_b": clinic_b,
        "patient": patient,
        "patient_b": patient_b,
        "doctor": doctor,
        "token_patient": token_patient,
        "token_doc": token_doc,
        "token_b_patient": token_b_patient,
    }


def test_doctor_upload_clinical_document_defaults_and_checksum(client: TestClient, doc_test_data):
    headers_doc = {"Authorization": f"Bearer {doc_test_data['token_doc']}"}
    patient_id = doc_test_data["patient"].id

    fake_file_content = b"%PDF-1.4 Fake PDF Content for XRay Report"
    files = {"file": ("xray_report.pdf", io.BytesIO(fake_file_content), "application/pdf")}
    data = {
        "document_type": "PANORAMIC_XRAY",
        "title": "Panoramik Röntgen 2026",
        "description": "Alt çene kontrol röntgeni",
    }

    res = client.post(f"/api/v1/doctor/patients/{patient_id}/documents", headers=headers_doc, data=data, files=files)
    assert res.status_code == 200
    doc_res = res.json()

    assert doc_res["title"] == "Panoramik Röntgen 2026"
    assert doc_res["patient_visible"] is False  # Directive verification: default must be False
    assert doc_res["checksum_sha256"] is not None
    assert len(doc_res["checksum_sha256"]) == 64  # SHA-256 hex string


def test_patient_visibility_isolation_and_file_download(client: TestClient, doc_test_data):
    headers_doc = {"Authorization": f"Bearer {doc_test_data['token_doc']}"}
    headers_patient = {"Authorization": f"Bearer {doc_test_data['token_patient']}"}
    patient_id = doc_test_data["patient"].id

    fake_bytes = b"\xff\xd8\xff\xe0\x00\x10JFIF_SAMPLE_IMAGE_DATA"

    files = {"file": ("sample.jpg", io.BytesIO(fake_bytes), "image/jpeg")}
    data = {
        "document_type": "INTRAORAL_PHOTO",
        "title": "Ağız İçi Fotoğraf",
        "patient_visible": "false",
    }

    # Upload document with patient_visible = False
    res_upload = client.post(f"/api/v1/doctor/patients/{patient_id}/documents", headers=headers_doc, data=data, files=files)
    doc_id = res_upload.json()["id"]

    # Patient list documents -> Hidden document should NOT appear in list
    res_patient_list = client.get("/api/v1/patient/documents", headers=headers_patient)
    assert res_patient_list.status_code == 200
    p_doc_ids = [d["id"] for d in res_patient_list.json()]
    assert doc_id not in p_doc_ids

    # Patient attempts to download hidden document file -> 403 Forbidden
    res_p_download = client.get(f"/api/v1/documents/{doc_id}/file", headers=headers_patient)
    assert res_p_download.status_code == 403

    # Doctor toggles patient_visible = True
    res_patch = client.patch(f"/api/v1/doctor/documents/{doc_id}", headers=headers_doc, json={"patient_visible": True})
    assert res_patch.status_code == 200
    assert res_patch.json()["patient_visible"] is True

    # Now patient can see document in list and download file
    res_patient_list2 = client.get("/api/v1/patient/documents", headers=headers_patient)
    p_doc_ids2 = [d["id"] for d in res_patient_list2.json()]
    assert doc_id in p_doc_ids2

    res_p_download2 = client.get(f"/api/v1/documents/{doc_id}/file", headers=headers_patient)
    assert res_p_download2.status_code == 200
    assert res_p_download2.content == fake_bytes


def test_cross_tenant_document_access_denied(client: TestClient, doc_test_data):
    headers_doc = {"Authorization": f"Bearer {doc_test_data['token_doc']}"}
    headers_b_patient = {"Authorization": f"Bearer {doc_test_data['token_b_patient']}"}
    patient_id = doc_test_data["patient"].id

    files = {"file": ("report.pdf", io.BytesIO(b"%PDF-1.4 Content"), "application/pdf")}
    data = {"document_type": "LAB_REPORT", "title": "Tahlil Raporu", "patient_visible": "true"}

    res_upload = client.post(f"/api/v1/doctor/patients/{patient_id}/documents", headers=headers_doc, data=data, files=files)
    doc_id = res_upload.json()["id"]

    # Clinic B patient attempts to download Clinic A document -> 404/403
    res_cross = client.get(f"/api/v1/documents/{doc_id}/file", headers=headers_b_patient)
    assert res_cross.status_code in (403, 404)

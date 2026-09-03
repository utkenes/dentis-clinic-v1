import io
import pytest
from fastapi.testclient import TestClient
from app.models.user import User, UserRole
from app.models.clinic import Clinic
from app.models.patient import Patient
from app.core.security import sifre_hashle, erisim_tokeni_olustur, verify_file_magic_bytes


@pytest.fixture
def file_sec_data(test_db):
    clinic = Clinic(name="File Sec Clinic", slug="file-sec-clinic", is_active=True)
    test_db.add(clinic)
    test_db.flush()

    doc_user = User(clinic_id=clinic.id, email="file_doc@test.com", password_hash=sifre_hashle("pass"), role=UserRole.DOCTOR)
    patient_user = User(clinic_id=clinic.id, email="file_patient@test.com", password_hash=sifre_hashle("pass"), role=UserRole.PATIENT)
    test_db.add_all([doc_user, patient_user])
    test_db.flush()

    patient = Patient(clinic_id=clinic.id, user_id=patient_user.id, first_name="File", last_name="Patient", phone="5559990011", email="file_patient@test.com")
    test_db.add(patient)
    test_db.commit()

    token_doc = erisim_tokeni_olustur({"sub": str(doc_user.id), "role": doc_user.role.value, "clinic_id": clinic.id, "auth_version": 1})
    token_patient = erisim_tokeni_olustur({"sub": str(patient_user.id), "role": patient_user.role.value, "clinic_id": clinic.id, "auth_version": 1})

    return {
        "clinic": clinic, "patient": patient,
        "token_doc": token_doc, "token_patient": token_patient,
    }


def test_file_magic_bytes_verification_utility():
    valid_pdf = b"%PDF-1.4 header content"
    invalid_pdf = b"NOT_A_PDF_HEADER"
    assert verify_file_magic_bytes(valid_pdf, "pdf") is True
    assert verify_file_magic_bytes(invalid_pdf, "pdf") is False

    valid_jpg = b"\xff\xd8\xff\xe0\x00\x10JFIF"
    invalid_jpg = b"FAKE_JPEG_BYTES"
    assert verify_file_magic_bytes(valid_jpg, "jpg") is True
    assert verify_file_magic_bytes(invalid_jpg, "jpg") is False


def test_forged_mime_magic_bytes_rejected(client: TestClient, file_sec_data):
    headers_doc = {"Authorization": f"Bearer {file_sec_data['token_doc']}"}
    patient_id = file_sec_data["patient"].id

    # Forged upload: extension is .pdf, but content is malicious script text
    forged_file = ("test.pdf", io.BytesIO(b"<script>alert('xss')</script>"), "application/pdf")
    data = {
        "document_type": "MEDICAL_REPORT",
        "title": "Forged Document Test",
    }
    res = client.post(
        f"/api/v1/doctor/patients/{patient_id}/documents",
        headers=headers_doc,
        data=data,
        files={"file": forged_file},
    )
    assert res.status_code == 400
    assert "UNSUPPORTED_FILE_TYPE" in res.json()["detail"]

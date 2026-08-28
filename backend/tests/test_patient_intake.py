import pytest
from datetime import datetime, date, time, timedelta, timezone
from fastapi.testclient import TestClient
from app.models.user import User, UserRole
from app.models.clinic import Clinic
from app.models.doctor import Doctor
from app.models.patient import Patient
from app.models.appointment import Appointment, AppointmentStatus
from app.core.security import sifre_hashle, erisim_tokeni_olustur


@pytest.fixture
def intake_test_data(test_db):
    clinic = Clinic(name="Intake Clinic", slug="intake-clinic", is_active=True)
    test_db.add(clinic)
    test_db.flush()

    patient_user = User(clinic_id=clinic.id, email="intake_patient@test.com", password_hash=sifre_hashle("pass"), role=UserRole.PATIENT)
    doc_user = User(clinic_id=clinic.id, email="intake_doc@test.com", password_hash=sifre_hashle("pass"), role=UserRole.DOCTOR)
    other_patient_user = User(clinic_id=clinic.id, email="other_patient@test.com", password_hash=sifre_hashle("pass"), role=UserRole.PATIENT)

    test_db.add_all([patient_user, doc_user, other_patient_user])
    test_db.flush()

    doctor = Doctor(clinic_id=clinic.id, user_id=doc_user.id, first_name="Mehmet", last_name="Kaya", specialty="Genel", is_active=True)
    patient = Patient(clinic_id=clinic.id, user_id=patient_user.id, first_name="Ali", last_name="Can", phone="5550001122", email="intake_patient@test.com")
    other_patient = Patient(clinic_id=clinic.id, user_id=other_patient_user.id, first_name="Fatma", last_name="Güneş", phone="5550003344", email="other_patient@test.com")

    test_db.add_all([doctor, patient, other_patient])
    test_db.flush()

    start_dt = datetime.now(timezone.utc) + timedelta(days=1)
    end_dt = start_dt + timedelta(minutes=30)
    appointment = Appointment(
        clinic_id=clinic.id,
        patient_id=patient.id,
        doctor_id=doctor.id,
        service_id=1,
        start_datetime=start_dt,
        end_datetime=end_dt,
        status=AppointmentStatus.CONFIRMED,
    )
    test_db.add(appointment)
    test_db.commit()

    token_patient = erisim_tokeni_olustur({"sub": str(patient_user.id)})
    token_doc = erisim_tokeni_olustur({"sub": str(doc_user.id)})
    token_other_patient = erisim_tokeni_olustur({"sub": str(other_patient_user.id)})

    return {
        "clinic": clinic,
        "patient": patient,
        "doctor": doctor,
        "appointment": appointment,
        "token_patient": token_patient,
        "token_doc": token_doc,
        "token_other_patient": token_other_patient,
    }


def test_patient_get_or_create_intake(client: TestClient, intake_test_data):
    headers = {"Authorization": f"Bearer {intake_test_data['token_patient']}"}
    app_id = intake_test_data["appointment"].id

    res = client.get(f"/api/v1/patient/appointments/{app_id}/intake", headers=headers)
    assert res.status_code == 200
    data = res.json()
    assert data["appointment_id"] == app_id
    assert data["status"] == "NOT_STARTED"
    assert data["version"] == 1


def test_patient_save_draft_and_submit_intake(client: TestClient, intake_test_data):
    headers = {"Authorization": f"Bearer {intake_test_data['token_patient']}"}
    app_id = intake_test_data["appointment"].id

    payload = {
        "medical_history": {"diabetes": True, "heart_disease": False},
        "allergies": {"medication_allergies": "Penisilin"},
        "medications": {"blood_thinners": True},
    }

    # 1. Draft Save
    res_draft = client.put(f"/api/v1/patient/appointments/{app_id}/intake?is_submit=false", json=payload, headers=headers)
    assert res_draft.status_code == 200
    assert res_draft.json()["status"] == "IN_PROGRESS"

    # 2. Final Submit
    res_submit = client.put(f"/api/v1/patient/appointments/{app_id}/intake?is_submit=true", json=payload, headers=headers)
    assert res_submit.status_code == 200
    sub_data = res_submit.json()
    assert sub_data["status"] == "COMPLETED"
    assert sub_data["submitted_at"] is not None


def test_patient_intake_versioning_on_resubmission(client: TestClient, intake_test_data):
    headers = {"Authorization": f"Bearer {intake_test_data['token_patient']}"}
    app_id = intake_test_data["appointment"].id

    payload_v1 = {"allergies": {"medication_allergies": "Penisilin"}}
    client.put(f"/api/v1/patient/appointments/{app_id}/intake?is_submit=true", json=payload_v1, headers=headers)

    payload_v2 = {"allergies": {"medication_allergies": "Penisilin, Aspirin"}}
    res_v2 = client.put(f"/api/v1/patient/appointments/{app_id}/intake?is_submit=true", json=payload_v2, headers=headers)

    assert res_v2.status_code == 200
    data_v2 = res_v2.json()
    assert data_v2["version"] == 2
    assert data_v2["previous_version_id"] is not None


def test_doctor_view_intake_and_warnings(client: TestClient, intake_test_data):
    headers_patient = {"Authorization": f"Bearer {intake_test_data['token_patient']}"}
    app_id = intake_test_data["appointment"].id

    # Submit intake with risks
    payload = {
        "medical_history": {"diabetes": True},
        "allergies": {"medication_allergies": "Penisilin"},
        "medications": {"blood_thinners": True},
    }
    client.put(f"/api/v1/patient/appointments/{app_id}/intake?is_submit=true", json=payload, headers=headers_patient)

    # Doctor views intake
    headers_doc = {"Authorization": f"Bearer {intake_test_data['token_doc']}"}
    res_doc = client.get(f"/api/v1/doctor/appointments/{app_id}/intake", headers=headers_doc)
    assert res_doc.status_code == 200
    data = res_doc.json()
    assert "intake" in data
    assert "warnings" in data
    assert data["warnings"]["has_allergies"] is True
    assert data["warnings"]["has_blood_thinners"] is True
    assert data["warnings"]["has_diabetes"] is True

    # Doctor reviews intake
    res_rev = client.patch(f"/api/v1/doctor/appointments/{app_id}/intake/review", headers=headers_doc)
    assert res_rev.status_code == 200
    assert res_rev.json()["status"] == "REVIEWED"


def test_intake_unauthorized_access(client: TestClient, intake_test_data):
    headers_other = {"Authorization": f"Bearer {intake_test_data['token_other_patient']}"}
    app_id = intake_test_data["appointment"].id

    res = client.get(f"/api/v1/patient/appointments/{app_id}/intake", headers=headers_other)
    assert res.status_code == 404

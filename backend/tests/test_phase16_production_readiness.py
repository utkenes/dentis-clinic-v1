import io
import pytest
from datetime import datetime, timedelta, timezone, date
from fastapi import status
from fastapi.testclient import TestClient

from app.main import app
from app.models.user import User, UserRole
from app.models.clinic import Clinic
from app.models.doctor import Doctor
from app.models.patient import Patient
from app.models.service import Service
from app.models.appointment import Appointment, AppointmentStatus, CancellationReason
from app.models.clinical import ClinicalRecord, ClinicalNote, ClinicalNoteAmendment
from app.models.consent import ConsentTemplate, PatientConsent, ConsentType, ConsentStatus
from app.models.patient_attachment import PatientAttachment, AttachmentCategory
from app.models.audit_log import AuditLog
from app.core.security import sifre_hashle, erisim_tokeni_olustur


def get_auth_header(user: User) -> dict:
    token = erisim_tokeni_olustur({"sub": str(user.id), "role": user.role.value, "clinic_id": user.clinic_id})
    return {"Authorization": f"Bearer {token}"}



@pytest.fixture
def setup_phase16_data(test_db):
    db = test_db

    # 1. Clinic
    clinic = Clinic(name="Phase16 Enterprise Clinic", slug="phase16-clinic", registration_code="REG-P16", address="Istanbul", phone="02125550000", is_active=True)

    db.add(clinic)
    db.flush()

    # 2. Users
    admin_user = User(
        email="phase16_admin@dentis.com",
        password_hash=sifre_hashle("Admin123!"),
        role=UserRole.ADMIN,
        clinic_id=clinic.id,
        is_active=True,
    )
    doctor_user = User(
        email="phase16_doctor@dentis.com",
        password_hash=sifre_hashle("Doctor123!"),
        role=UserRole.DOCTOR,
        clinic_id=clinic.id,
        is_active=True,
    )
    patient_user1 = User(
        email="phase16_pat1@dentis.com",
        password_hash=sifre_hashle("Patient123!"),
        role=UserRole.PATIENT,
        clinic_id=clinic.id,
        is_active=True,
    )
    patient_user2 = User(
        email="phase16_pat2@dentis.com",
        password_hash=sifre_hashle("Patient123!"),
        role=UserRole.PATIENT,
        clinic_id=clinic.id,
        is_active=True,
    )

    db.add_all([admin_user, doctor_user, patient_user1, patient_user2])
    db.flush()

    # 3. Doctor Entity
    doctor = Doctor(
        clinic_id=clinic.id,
        user_id=doctor_user.id,
        first_name="Enes",
        last_name="Utku",
        specialty="Implantology",
        is_active=True,
    )

    db.add(doctor)
    db.flush()

    # 4. Service
    service = Service(
        clinic_id=clinic.id,
        name="Dental Implant Surgery",
        duration_minutes=60,
        is_active=True,
    )

    db.add(service)
    db.flush()

    # 5. Patients
    patient1 = Patient(
        clinic_id=clinic.id,
        user_id=patient_user1.id,
        first_name="Ahmet",
        last_name="Yilmaz",
        phone="05551234567",
        email="ahmet@example.com",
        identity_number="12345678901",
        date_of_birth="1990-01-01",
        is_archived=False,
    )
    patient2 = Patient(
        clinic_id=clinic.id,
        user_id=patient_user2.id,
        first_name="Ahmet",
        last_name="Yilmaz",
        phone="05551234567",
        email="ahmet.dup@example.com",
        identity_number="12345678901",
        date_of_birth="1990-01-01",
        is_archived=False,
    )
    db.add_all([patient1, patient2])
    db.flush()

    db.commit()

    return {
        "clinic": clinic,
        "admin_user": admin_user,
        "doctor_user": doctor_user,
        "doctor": doctor,
        "service": service,
        "patient1": patient1,
        "patient2": patient2,
    }


def test_appointment_conflict_and_admin_override(client, setup_phase16_data, test_db):
    db = test_db
    data = setup_phase16_data
    headers = get_auth_header(data["admin_user"])


    start_time = datetime.now(timezone.utc).replace(microsecond=0) + timedelta(days=1)
    end_time = start_time + timedelta(minutes=60)

    # 1. Create first appointment
    app1 = Appointment(
        clinic_id=data["clinic"].id,
        patient_id=data["patient1"].id,
        doctor_id=data["doctor"].id,
        service_id=data["service"].id,
        start_datetime=start_time,
        end_datetime=end_time,
        status=AppointmentStatus.CONFIRMED,
    )
    db.add(app1)
    db.commit()

    # 2. Try to reschedule/book conflicting appointment without override -> expect 409
    reschedule_payload = {
        "new_start_datetime": start_time.isoformat(),
        "new_end_datetime": end_time.isoformat(),
        "reschedule_reason": "Urgent change",
        "is_admin_override": False,
    }
    response = client.post(
        f"/api/v1/admin/appointments/{app1.id}/reschedule",
        json=reschedule_payload,
        headers=headers,
    )
    # Since it's the same appointment ID, exclude_appointment_id allows self-reschedule, but let's test conflict on another app!
    app2 = Appointment(
        clinic_id=data["clinic"].id,
        patient_id=data["patient2"].id,
        doctor_id=data["doctor"].id,
        service_id=data["service"].id,
        start_datetime=start_time + timedelta(days=2),
        end_datetime=start_time + timedelta(days=2, minutes=60),
        status=AppointmentStatus.CONFIRMED,
    )
    db.add(app2)
    db.commit()

    # Try rescheduling app2 into app1's slot without override
    conflict_reschedule = {
        "new_start_datetime": start_time.isoformat(),
        "new_end_datetime": end_time.isoformat(),
        "reschedule_reason": "Moving app2 to app1 slot",
        "is_admin_override": False,
    }
    response = client.post(
        f"/api/v1/admin/appointments/{app2.id}/reschedule",
        json=conflict_reschedule,
        headers=headers,
    )
    assert response.status_code == status.HTTP_409_CONFLICT
    assert "APPOINTMENT_CONFLICT" in response.json()["detail"]

    # 3. Reschedule with Admin Override
    override_reschedule = {
        "new_start_datetime": start_time.isoformat(),
        "new_end_datetime": end_time.isoformat(),
        "reschedule_reason": "Overriding conflict",
        "is_admin_override": True,
        "override_reason": "Emergency double booking approved by Lead Doctor",
    }
    response_override = client.post(
        f"/api/v1/admin/appointments/{app2.id}/reschedule",
        json=override_reschedule,
        headers=headers,
    )
    assert response_override.status_code == status.HTTP_200_OK
    assert response_override.json()["is_admin_override"] is True


def test_cancellation_reason_system(client, setup_phase16_data, test_db):
    db = test_db
    data = setup_phase16_data
    headers = get_auth_header(data["admin_user"])

    start_time = datetime.now(timezone.utc) + timedelta(days=3)
    app_obj = Appointment(
        clinic_id=data["clinic"].id,
        patient_id=data["patient1"].id,
        doctor_id=data["doctor"].id,
        service_id=data["service"].id,
        start_datetime=start_time,
        end_datetime=start_time + timedelta(minutes=60),
        status=AppointmentStatus.CONFIRMED,
    )
    db.add(app_obj)
    db.commit()

    cancel_payload = {
        "cancellation_reason": CancellationReason.PATIENT_REQUEST.value,
        "cancellation_note": "Patient requested reschedule due to work schedule conflict.",
    }
    res = client.post(
        f"/api/v1/admin/appointments/{app_obj.id}/cancel",
        json=cancel_payload,
        headers=headers,
    )
    assert res.status_code == status.HTTP_200_OK
    res_data = res.json()
    assert res_data["status"] == AppointmentStatus.CANCELLED.value
    assert res_data["cancellation_reason"] == CancellationReason.PATIENT_REQUEST.value
    assert res_data["cancelled_by_role"] == UserRole.ADMIN.value


def test_clinical_note_finalization_and_amendments(client, setup_phase16_data, test_db):
    db = test_db
    data = setup_phase16_data
    headers = get_auth_header(data["admin_user"])


    # 1. Get or create clinical record
    rec = ClinicalRecord(clinic_id=data["clinic"].id, patient_id=data["patient1"].id)
    db.add(rec)
    db.commit()

    # 2. Add draft clinical note
    note_payload = {"note_type": "EXAMINATION", "content": "Initial examination: Tooth 16 caries observed."}
    res_create = client.post(
        f"/api/v1/admin/patients/{data['patient1'].id}/clinical-notes",
        json=note_payload,
        headers=headers,
    )
    assert res_create.status_code == status.HTTP_201_CREATED
    note_id = res_create.json()["id"]

    # 3. Finalize clinical note
    res_finalize = client.post(
        f"/api/v1/admin/patients/{data['patient1'].id}/clinical-notes/{note_id}/finalize",
        headers=headers,
    )
    assert res_finalize.status_code == status.HTTP_200_OK
    assert res_finalize.json()["is_finalized"] is True

    # 4. Try updating finalized note directly -> expect 409 Conflict
    res_update = client.patch(
        f"/api/v1/admin/patients/{data['patient1'].id}/clinical-notes/{note_id}",
        json={"content": "Attempting unauthorized edit"},
        headers=headers,
    )
    assert res_update.status_code == status.HTTP_409_CONFLICT
    assert "FINALIZED_NOTE_IMMUTABLE" in res_update.json()["detail"]

    # 5. Append amendment to finalized note
    amendment_payload = {
        "content": "Addendum: X-Ray confirmed pulp involvement on tooth 16.",
        "reason": "New diagnostic radiograph results received.",
    }
    res_amend = client.post(
        f"/api/v1/admin/patients/{data['patient1'].id}/clinical-notes/{note_id}/amendments",
        json=amendment_payload,
        headers=headers,
    )
    assert res_amend.status_code == status.HTTP_201_CREATED
    assert res_amend.json()["reason"] == "New diagnostic radiograph results received."


def test_patient_duplicate_detection_and_merge(client, setup_phase16_data, test_db):
    db = test_db
    data = setup_phase16_data
    admin_headers = get_auth_header(data["admin_user"])

    # 1. Find duplicates
    res_dup = client.get("/api/v1/admin/patients/duplicates", headers=admin_headers)
    assert res_dup.status_code == status.HTTP_200_OK
    duplicates = res_dup.json()
    assert len(duplicates) >= 1

    # 2. Merge secondary into primary patient
    merge_payload = {
        "primary_patient_id": data["patient1"].id,
        "secondary_patient_id": data["patient2"].id,
    }
    res_merge = client.post(
        "/api/v1/admin/patients/merge",
        json=merge_payload,
        headers=admin_headers,
    )
    assert res_merge.status_code == status.HTTP_200_OK

    # Verify secondary patient is soft-archived
    db.refresh(data["patient2"])
    assert data["patient2"].is_archived is True
    assert data["patient2"].merged_into_patient_id == data["patient1"].id


def test_patient_attachments(client, setup_phase16_data, test_db):
    db = test_db
    data = setup_phase16_data
    headers = get_auth_header(data["admin_user"])

    # Upload test image attachment with valid PNG magic bytes
    file_content = b"\x89PNG\r\n\x1a\n_fake_image_binary_content"

    files = {"file": ("xray_panoramic.png", io.BytesIO(file_content), "image/png")}
    form_data = {"category": AttachmentCategory.XRAY.value, "notes": "Panoramic X-Ray"}

    res_upload = client.post(
        f"/api/v1/patients/{data['patient1'].id}/attachments",
        data=form_data,
        files=files,
        headers=headers,
    )
    assert res_upload.status_code == status.HTTP_201_CREATED
    att_data = res_upload.json()
    att_id = att_data["id"]
    assert att_data["category"] == AttachmentCategory.XRAY.value

    # Download attachment
    res_download = client.get(
        f"/api/v1/patients/{data['patient1'].id}/attachments/{att_id}/download",
        headers=headers,
    )
    assert res_download.status_code == status.HTTP_200_OK
    assert res_download.content == file_content


def test_consent_management(client, setup_phase16_data, test_db):
    db = test_db
    data = setup_phase16_data
    headers = get_auth_header(data["admin_user"])

    # 1. Create Consent Template
    template_payload = {
        "name": "Implant Surgery Consent Form",
        "consent_type": ConsentType.IMPLANT_CONSENT.value,
        "content": "I hereby consent to dental implant surgery version 1.",
    }
    res_tmpl = client.post("/api/v1/admin/consents/templates", json=template_payload, headers=headers)
    assert res_tmpl.status_code == status.HTTP_201_CREATED
    tmpl_id = res_tmpl.json()["id"]

    # 2. Issue consent to patient
    issue_payload = {"patient_id": data["patient1"].id, "template_id": tmpl_id}
    res_issue = client.post("/api/v1/admin/consents/issue", json=issue_payload, headers=headers)
    assert res_issue.status_code == status.HTTP_201_CREATED
    consent_id = res_issue.json()["id"]

    # 3. Update template content -> increments version to 2
    client.patch(
        f"/api/v1/admin/consents/templates/{tmpl_id}",
        json={"content": "I hereby consent to dental implant surgery version 2 with updated risks."},
        headers=headers,
    )

    # 4. Verify issued consent retains original version 1 content snapshot!
    res_consents = client.get(f"/api/v1/admin/consents/patient/{data['patient1'].id}", headers=headers)
    assert res_consents.status_code == status.HTTP_200_OK
    issued_list = res_consents.json()
    assert issued_list[0]["template_version"] == 1
    assert "version 1" in issued_list[0]["content_snapshot"]


def test_global_admin_search_and_csv_exports(client, setup_phase16_data, test_db):
    db = test_db
    data = setup_phase16_data
    admin_headers = get_auth_header(data["admin_user"])


    # Global search query
    res_search = client.get("/api/v1/admin/search?q=Ahmet", headers=admin_headers)
    assert res_search.status_code == status.HTTP_200_OK
    search_data = res_search.json()
    assert search_data["total"] >= 1
    assert len(search_data["items"]) >= 1

    # CSV Exports
    res_pat_csv = client.get("/api/v1/admin/export/patients", headers=admin_headers)
    assert res_pat_csv.status_code == status.HTTP_200_OK
    assert "text/csv" in res_pat_csv.headers["content-type"]

    res_app_csv = client.get("/api/v1/admin/export/appointments", headers=admin_headers)
    assert res_app_csv.status_code == status.HTTP_200_OK

    res_log_csv = client.get("/api/v1/admin/export/audit-logs", headers=admin_headers)
    assert res_log_csv.status_code == status.HTTP_200_OK

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from datetime import datetime, timezone, timedelta
from app.models.user import User, UserRole
from app.models.doctor import Doctor
from app.models.patient import Patient
from app.models.instruction import PostTreatmentInstructionTemplate, PatientInstruction
from app.core.security import sifre_hashle, erisim_tokeni_olustur


def test_instruction_template_and_patient_instruction_flow(client: TestClient, test_db: Session):
    db = test_db

    u_admin = User(clinic_id=1, email="inst_admin@baldental.com", password_hash=sifre_hashle("Pass123!"), role=UserRole.ADMIN, is_active=True)
    u_doc = User(clinic_id=1, email="inst_doc@baldental.com", password_hash=sifre_hashle("Pass123!"), role=UserRole.DOCTOR, is_active=True)
    u_pat = User(clinic_id=1, email="inst_pat@baldental.com", password_hash=sifre_hashle("Pass123!"), role=UserRole.PATIENT, is_active=True)
    db.add_all([u_admin, u_doc, u_pat])
    db.flush()

    doctor = Doctor(clinic_id=1, user_id=u_doc.id, first_name="Talimat", last_name="Doktoru", specialty="Cerrahi", is_active=True)
    patient = Patient(clinic_id=1, user_id=u_pat.id, first_name="Talimat", last_name="Hastası", phone="05559990033", email=u_pat.email)
    db.add_all([doctor, patient])
    db.flush()

    from app.models.appointment import Appointment
    app_link = Appointment(
        clinic_id=1,
        doctor_id=doctor.id,
        patient_id=patient.id,
        service_id=1,
        start_datetime=datetime.now(timezone.utc) + timedelta(days=1),
        end_datetime=datetime.now(timezone.utc) + timedelta(days=1, minutes=30),
        status="CONFIRMED",
    )
    db.add(app_link)
    db.commit()

    token_admin = erisim_tokeni_olustur({"sub": str(u_admin.id), "role": u_admin.role.value, "clinic_id": 1})
    headers_admin = {"Authorization": f"Bearer {token_admin}"}

    token_doc = erisim_tokeni_olustur({"sub": str(u_doc.id), "role": u_doc.role.value, "clinic_id": 1})
    headers_doc = {"Authorization": f"Bearer {token_doc}"}

    token_pat = erisim_tokeni_olustur({"sub": str(u_pat.id), "role": u_pat.role.value, "clinic_id": 1})
    headers_pat = {"Authorization": f"Bearer {token_pat}"}

    # 1. Admin creates Instruction Template
    resp_temp = client.post("/api/v1/admin/instruction-templates", json={
        "title": "Gömülü Diş Operasyonu Bakım Rehberi",
        "procedure_type": "EXTRACTION",
        "content": "Orijinal Şablon Metni: 1. Buz kompresi yapınız. 2. Sıcak gıda tüketmeyiniz."
    }, headers=headers_admin)
    assert resp_temp.status_code == 201
    tmpl_data = resp_temp.json()
    tmpl_id = tmpl_data["id"]

    # 2. Doctor fetches templates
    resp_doc_tmpls = client.get("/api/v1/doctor/instruction-templates", headers=headers_doc)
    assert resp_doc_tmpls.status_code == 200
    assert any(t["id"] == tmpl_id for t in resp_doc_tmpls.json())

    # 3. Doctor issues instruction to patient (with snapshot)
    resp_issue = client.post(f"/api/v1/doctor/patients/{patient.id}/instructions", json={
        "template_id": tmpl_id,
        "title": tmpl_data["title"],
        "content_snapshot": tmpl_data["content"] + " Ek not: İlk gece yastığı yüksek tutunuz."
    }, headers=headers_doc)
    assert resp_issue.status_code == 201
    inst_data = resp_issue.json()

    # 4. Admin updates the original template
    client.patch(f"/api/v1/admin/instruction-templates/{tmpl_id}", json={
        "content": "GÜNCELLENMİŞ YENİ ŞABLON METNİ"
    }, headers=headers_admin)

    # 5. Verify patient's issued instruction snapshot remains UNCHANGED (Immutable)
    resp_pat_insts = client.get("/api/v1/patient/instructions", headers=headers_pat)
    assert resp_pat_insts.status_code == 200
    pat_insts = resp_pat_insts.json()
    assert len(pat_insts) == 1
    assert "Orijinal Şablon Metni" in pat_insts[0]["content_snapshot"]
    assert "GÜNCELLENMİŞ YENİ ŞABLON METNİ" not in pat_insts[0]["content_snapshot"]

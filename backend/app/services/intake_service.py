import json
from datetime import datetime, timezone
from typing import Optional, Dict, Any, Tuple, List
from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from app.models.user import User, UserRole
from app.models.patient import Patient
from app.models.doctor import Doctor
from app.models.appointment import Appointment
from app.models.patient_intake import PatientIntake, IntakeStatus
from app.schemas.phase13 import PatientIntakePayload, IntakeWarningsResponse
from app.services import audit_service


def _parse_json_dict(text: Optional[str]) -> Dict[str, Any]:
    if not text:
        return {}
    try:
        return json.loads(text)
    except Exception:
        return {}


def _dump_json_dict(data: Optional[Dict[str, Any]]) -> Optional[str]:
    if data is None:
        return None
    return json.dumps(data, ensure_ascii=False)


def _get_patient_from_user(db: Session, user: User) -> Patient:
    if user.role != UserRole.PATIENT:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Bu işlem hasta oturumu gerektirir.")
    patient = db.query(Patient).filter(Patient.user_id == user.id, Patient.clinic_id == user.clinic_id).first()
    if not patient:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Hasta profili bulunamadı.")
    return patient


def get_or_create_appointment_intake(db: Session, patient_user: User, appointment_id: int) -> PatientIntake:
    patient = _get_patient_from_user(db, patient_user)
    appointment = db.query(Appointment).filter(
        Appointment.id == appointment_id,
        Appointment.clinic_id == patient_user.clinic_id,
        Appointment.patient_id == patient.id,
    ).first()

    if not appointment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Randevu bulunamadı veya bu hastaya ait değil.")

    intake = db.query(PatientIntake).filter(
        PatientIntake.appointment_id == appointment_id,
        PatientIntake.clinic_id == patient_user.clinic_id,
    ).order_by(PatientIntake.version.desc()).first()

    if not intake:
        intake = PatientIntake(
            clinic_id=patient_user.clinic_id,
            patient_id=patient.id,
            appointment_id=appointment.id,
            status=IntakeStatus.NOT_STARTED,
            version=1,
            personal_info=_dump_json_dict({
                "first_name": patient.first_name,
                "last_name": patient.last_name,
                "phone": patient.phone,
                "email": patient.email,
            }),
        )
        db.add(intake)
        db.commit()
        db.refresh(intake)

    return intake


def save_draft_intake(db: Session, patient_user: User, appointment_id: int, payload: PatientIntakePayload) -> PatientIntake:
    intake = get_or_create_appointment_intake(db, patient_user, appointment_id)

    if payload.personal_info is not None:
        intake.personal_info = _dump_json_dict(payload.personal_info)
    if payload.medical_history is not None:
        intake.medical_history = _dump_json_dict(payload.medical_history)
    if payload.medications is not None:
        intake.medications = _dump_json_dict(payload.medications)
    if payload.allergies is not None:
        intake.allergies = _dump_json_dict(payload.allergies)
    if payload.special_conditions is not None:
        intake.special_conditions = _dump_json_dict(payload.special_conditions)
    if payload.dental_complaint is not None:
        intake.dental_complaint = _dump_json_dict(payload.dental_complaint)
    if payload.lifestyle is not None:
        intake.lifestyle = _dump_json_dict(payload.lifestyle)

    if intake.status == IntakeStatus.NOT_STARTED:
        intake.status = IntakeStatus.IN_PROGRESS

    db.commit()
    db.refresh(intake)
    return intake


def submit_intake(db: Session, patient_user: User, appointment_id: int, payload: PatientIntakePayload) -> PatientIntake:
    current_intake = get_or_create_appointment_intake(db, patient_user, appointment_id)
    now = datetime.now(timezone.utc)

    # Versioning: If current intake was already COMPLETED or REVIEWED, retain history via previous_version_id
    if current_intake.status in (IntakeStatus.COMPLETED, IntakeStatus.REVIEWED):
        new_intake = PatientIntake(
            clinic_id=patient_user.clinic_id,
            patient_id=current_intake.patient_id,
            appointment_id=current_intake.appointment_id,
            status=IntakeStatus.COMPLETED,
            version=current_intake.version + 1,
            previous_version_id=current_intake.id,
            personal_info=_dump_json_dict(payload.personal_info) if payload.personal_info is not None else current_intake.personal_info,
            medical_history=_dump_json_dict(payload.medical_history) if payload.medical_history is not None else current_intake.medical_history,
            medications=_dump_json_dict(payload.medications) if payload.medications is not None else current_intake.medications,
            allergies=_dump_json_dict(payload.allergies) if payload.allergies is not None else current_intake.allergies,
            special_conditions=_dump_json_dict(payload.special_conditions) if payload.special_conditions is not None else current_intake.special_conditions,
            dental_complaint=_dump_json_dict(payload.dental_complaint) if payload.dental_complaint is not None else current_intake.dental_complaint,
            lifestyle=_dump_json_dict(payload.lifestyle) if payload.lifestyle is not None else current_intake.lifestyle,
            submitted_at=now,
        )
        db.add(new_intake)
        target_intake = new_intake
    else:
        if payload.personal_info is not None:
            current_intake.personal_info = _dump_json_dict(payload.personal_info)
        if payload.medical_history is not None:
            current_intake.medical_history = _dump_json_dict(payload.medical_history)
        if payload.medications is not None:
            current_intake.medications = _dump_json_dict(payload.medications)
        if payload.allergies is not None:
            current_intake.allergies = _dump_json_dict(payload.allergies)
        if payload.special_conditions is not None:
            current_intake.special_conditions = _dump_json_dict(payload.special_conditions)
        if payload.dental_complaint is not None:
            current_intake.dental_complaint = _dump_json_dict(payload.dental_complaint)
        if payload.lifestyle is not None:
            current_intake.lifestyle = _dump_json_dict(payload.lifestyle)

        current_intake.status = IntakeStatus.COMPLETED
        current_intake.submitted_at = now
        target_intake = current_intake

    db.flush()

    audit_service.log_audit(
        db=db,
        clinic_id=patient_user.clinic_id,
        actor_user=patient_user,
        action="PATIENT_INTAKE_SUBMIT",
        entity_type="PATIENT_INTAKE",
        entity_id=target_intake.id,
        new_values={"appointment_id": appointment_id, "version": target_intake.version},
    )

    db.commit()
    db.refresh(target_intake)
    return target_intake


def get_doctor_appointment_intake(db: Session, doctor: Doctor, appointment_id: int) -> Tuple[PatientIntake, IntakeWarningsResponse]:
    appointment = db.query(Appointment).filter(
        Appointment.id == appointment_id,
        Appointment.clinic_id == doctor.clinic_id,
        Appointment.doctor_id == doctor.id,
    ).first()

    if not appointment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Randevu bulunamadı veya doktora atanmış değil.")

    intake = db.query(PatientIntake).filter(
        PatientIntake.appointment_id == appointment_id,
        PatientIntake.clinic_id == doctor.clinic_id,
    ).order_by(PatientIntake.version.desc()).first()

    if not intake:
        # Generate default empty intake
        intake = PatientIntake(
            clinic_id=doctor.clinic_id,
            patient_id=appointment.patient_id,
            appointment_id=appointment.id,
            status=IntakeStatus.NOT_STARTED,
            version=1,
        )

    warnings = get_intake_warnings(intake)
    return intake, warnings


def review_intake(db: Session, doctor: Doctor, appointment_id: int, actor_user: User) -> PatientIntake:
    intake, _ = get_doctor_appointment_intake(db, doctor, appointment_id)
    if intake.id is None or intake.status == IntakeStatus.NOT_STARTED:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Doldurulmamış form incelenemez.")

    intake.status = IntakeStatus.REVIEWED
    intake.reviewed_at = datetime.now(timezone.utc)
    intake.reviewed_by_doctor_id = doctor.id
    db.flush()

    audit_service.log_audit(
        db=db,
        clinic_id=doctor.clinic_id,
        actor_user=actor_user,
        action="DOCTOR_INTAKE_REVIEW",
        entity_type="PATIENT_INTAKE",
        entity_id=intake.id,
        new_values={"appointment_id": appointment_id, "doctor_id": doctor.id},
    )

    db.commit()
    db.refresh(intake)
    return intake


def get_intake_warnings(intake: PatientIntake) -> IntakeWarningsResponse:
    med_hist = _parse_json_dict(intake.medical_history)
    meds = _parse_json_dict(intake.medications)
    allergies = _parse_json_dict(intake.allergies)
    special = _parse_json_dict(intake.special_conditions)

    warning_list: List[str] = []

    has_allergies = any([
        allergies.get("medication_allergies"),
        allergies.get("latex_allergy"),
        allergies.get("local_anesthetic_allergy"),
        allergies.get("other_allergies"),
    ])
    if has_allergies:
        warning_list.append("⚠️ HASTANIN ALERJİ KAYDI BULUNMAKTADIR.")

    has_blood_thinners = bool(meds.get("blood_thinners") or meds.get("kan_sulandirici"))
    if has_blood_thinners:
        warning_list.append("⚠️ HASTA KAN SULANDIRICI İLAÇ KULLANMAKTADIR.")

    has_diabetes = bool(med_hist.get("diabetes") or med_hist.get("diyabet"))
    if has_diabetes:
        warning_list.append("⚠️ HASTANIN DİYABET (ŞEKER) ÖZGEÇMİŞİ BULUNMAKTADIR.")

    has_heart_disease = bool(med_hist.get("heart_disease") or med_hist.get("kalp_hastaligi") or med_hist.get("hypertension"))
    if has_heart_disease:
        warning_list.append("⚠️ HASTANIN KALP / TANSİYON RİSKİ BULUNMAKTADIR.")

    is_pregnant = bool(special.get("is_pregnant") or special.get("hamilelik"))
    if is_pregnant:
        warning_list.append("⚠️ HASTA HAMİLELİK DURUMU BİLDİRMİŞTİR.")

    return IntakeWarningsResponse(
        has_allergies=has_allergies,
        has_blood_thinners=has_blood_thinners,
        has_diabetes=has_diabetes,
        has_heart_disease=has_heart_disease,
        is_pregnant=is_pregnant,
        warning_list=warning_list,
    )

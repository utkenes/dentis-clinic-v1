from datetime import datetime, timezone
from typing import List, Dict, Any
from sqlalchemy import func, or_, and_
from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from app.models.patient import Patient
from app.models.appointment import Appointment
from app.models.clinical import ClinicalRecord, ToothFinding, TreatmentPlan, ClinicalProcedure, ClinicalNote
from app.models.prescription import Prescription
from app.models.dental_lab import LabJob
from app.models.recall_task import Recall, ClinicalTask
from app.models.patient_intake import PatientIntake
from app.models.clinical_document import ClinicalDocument
from app.models.patient_attachment import PatientAttachment
from app.models.consent import PatientConsent
from app.models.patient_preference import PatientPreference
from app.models.notification import Notification
from app.models.user import User
from app.services import audit_service


def find_duplicate_patients(db: Session, clinic_id: int) -> List[Dict[str, Any]]:
    """
    Finds potential duplicate patient records based on signals:
    - Same phone number
    - Same email address
    - Same identity number (TCKN/Passport)
    - Same normalized full name + date of birth
    """
    patients = (
        db.query(Patient)
        .filter(Patient.clinic_id == clinic_id, Patient.is_archived == False)
        .all()
    )

    seen_pairs = set()
    matches = []

    # Map indexes for quick matching
    phone_map: Dict[str, List[Patient]] = {}
    email_map: Dict[str, List[Patient]] = {}
    identity_map: Dict[str, List[Patient]] = {}
    name_dob_map: Dict[str, List[Patient]] = {}

    for p in patients:
        norm_phone = p.phone.strip().replace(" ", "").replace("-", "") if p.phone else ""
        norm_email = p.email.strip().lower() if p.email else ""
        norm_identity = p.identity_number.strip() if p.identity_number else ""
        norm_name_dob = f"{p.first_name.strip().lower()}_{p.last_name.strip().lower()}_{p.date_of_birth or ''}"

        if norm_phone:
            phone_map.setdefault(norm_phone, []).append(p)
        if norm_email:
            email_map.setdefault(norm_email, []).append(p)
        if norm_identity:
            identity_map.setdefault(norm_identity, []).append(p)
        if p.first_name and p.last_name and p.date_of_birth:
            name_dob_map.setdefault(norm_name_dob, []).append(p)

    def add_match(p1: Patient, p2: Patient, reason: str):
        pair_key = tuple(sorted([p1.id, p2.id]))
        if pair_key not in seen_pairs:
            seen_pairs.add(pair_key)
            matches.append({
                "match_reason": reason,
                "primary_patient": p1,
                "duplicate_patient": p2,
            })

    # Phone matches
    for plist in phone_map.values():
        if len(plist) > 1:
            for i in range(len(plist)):
                for j in range(i + 1, len(plist)):
                    add_match(plist[i], plist[j], "SAME_PHONE")

    # Email matches
    for plist in email_map.values():
        if len(plist) > 1:
            for i in range(len(plist)):
                for j in range(i + 1, len(plist)):
                    add_match(plist[i], plist[j], "SAME_EMAIL")

    # Identity matches
    for plist in identity_map.values():
        if len(plist) > 1:
            for i in range(len(plist)):
                for j in range(i + 1, len(plist)):
                    add_match(plist[i], plist[j], "SAME_IDENTITY_NUMBER")

    # Name + DOB matches
    for plist in name_dob_map.values():
        if len(plist) > 1:
            for i in range(len(plist)):
                for j in range(i + 1, len(plist)):
                    add_match(plist[i], plist[j], "SAME_NAME_AND_DOB")

    return matches


def merge_patients(
    db: Session,
    clinic_id: int,
    primary_patient_id: int,
    secondary_patient_id: int,
    current_user: User,
) -> Patient:
    """
    Non-destructively merges secondary_patient into primary_patient.
    Transfers ALL 11 child relation categories in a single atomic transaction,
    then soft-archives secondary_patient.
    """
    if primary_patient_id == secondary_patient_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Bir hasta kaydı kendisiyle birleştirilemez."
        )

    primary = (
        db.query(Patient)
        .filter(Patient.id == primary_patient_id, Patient.clinic_id == clinic_id)
        .with_for_update()
        .first()
    )
    secondary = (
        db.query(Patient)
        .filter(Patient.id == secondary_patient_id, Patient.clinic_id == clinic_id)
        .with_for_update()
        .first()
    )

    if not primary or not secondary:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Birleştirilecek hasta kayıtları bulunamadı."
        )

    if secondary.is_archived:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="İkincil hasta zaten birleştirilmiş veya arşivlenmiştir."
        )

    now_utc = datetime.now(timezone.utc)

    # 1. Appointments
    db.query(Appointment).filter(
        Appointment.clinic_id == clinic_id,
        Appointment.patient_id == secondary_patient_id
    ).update({"patient_id": primary_patient_id}, synchronize_session=False)

    # 2. Clinical Records
    db.query(ClinicalRecord).filter(
        ClinicalRecord.clinic_id == clinic_id,
        ClinicalRecord.patient_id == secondary_patient_id
    ).update({"patient_id": primary_patient_id}, synchronize_session=False)

    # 3. Tooth Findings
    db.query(ToothFinding).filter(
        ToothFinding.clinic_id == clinic_id,
        ToothFinding.patient_id == secondary_patient_id
    ).update({"patient_id": primary_patient_id}, synchronize_session=False)

    # 4. Treatment Plans
    db.query(TreatmentPlan).filter(
        TreatmentPlan.clinic_id == clinic_id,
        TreatmentPlan.patient_id == secondary_patient_id
    ).update({"patient_id": primary_patient_id}, synchronize_session=False)

    # 5. Clinical Procedures
    db.query(ClinicalProcedure).filter(
        ClinicalProcedure.clinic_id == clinic_id,
        ClinicalProcedure.patient_id == secondary_patient_id
    ).update({"patient_id": primary_patient_id}, synchronize_session=False)

    # 6. Clinical Notes
    db.query(ClinicalNote).filter(
        ClinicalNote.clinic_id == clinic_id,
        ClinicalNote.patient_id == secondary_patient_id
    ).update({"patient_id": primary_patient_id}, synchronize_session=False)

    # 7. Prescriptions
    db.query(Prescription).filter(
        Prescription.clinic_id == clinic_id,
        Prescription.patient_id == secondary_patient_id
    ).update({"patient_id": primary_patient_id}, synchronize_session=False)

    # 8. Lab Jobs
    db.query(LabJob).filter(
        LabJob.clinic_id == clinic_id,
        LabJob.patient_id == secondary_patient_id
    ).update({"patient_id": primary_patient_id}, synchronize_session=False)

    # 9. Recalls & Clinical Tasks
    db.query(Recall).filter(
        Recall.clinic_id == clinic_id,
        Recall.patient_id == secondary_patient_id
    ).update({"patient_id": primary_patient_id}, synchronize_session=False)

    db.query(ClinicalTask).filter(
        ClinicalTask.clinic_id == clinic_id,
        ClinicalTask.patient_id == secondary_patient_id
    ).update({"patient_id": primary_patient_id}, synchronize_session=False)

    # 10. Patient Intakes, Documents, Attachments, Consents, Preferences, Notifications
    db.query(PatientIntake).filter(
        PatientIntake.clinic_id == clinic_id,
        PatientIntake.patient_id == secondary_patient_id
    ).update({"patient_id": primary_patient_id}, synchronize_session=False)

    db.query(ClinicalDocument).filter(
        ClinicalDocument.clinic_id == clinic_id,
        ClinicalDocument.patient_id == secondary_patient_id
    ).update({"patient_id": primary_patient_id}, synchronize_session=False)

    db.query(PatientAttachment).filter(
        PatientAttachment.clinic_id == clinic_id,
        PatientAttachment.patient_id == secondary_patient_id
    ).update({"patient_id": primary_patient_id}, synchronize_session=False)

    db.query(PatientConsent).filter(
        PatientConsent.clinic_id == clinic_id,
        PatientConsent.patient_id == secondary_patient_id
    ).update({"patient_id": primary_patient_id}, synchronize_session=False)

    db.query(PatientPreference).filter(
        PatientPreference.clinic_id == clinic_id,
        PatientPreference.patient_id == secondary_patient_id
    ).update({"patient_id": primary_patient_id}, synchronize_session=False)

    db.query(Notification).filter(
        Notification.clinic_id == clinic_id,
        Notification.user_id == secondary.user_id
    ).update({"user_id": primary.user_id}, synchronize_session=False)


    # Soft-archive secondary patient
    secondary.is_archived = True
    secondary.merged_into_patient_id = primary_patient_id
    secondary.merged_at = now_utc
    secondary.merged_by_user_id = current_user.id

    audit_service.log_audit(
        db=db,
        clinic_id=clinic_id,
        actor_user=current_user,
        action="PATIENT_MERGED",
        entity_type="patient",
        entity_id=primary.id,
        old_values={"secondary_patient_id": secondary.id},
        new_values={"primary_patient_id": primary.id, "merged_at": now_utc.isoformat()}
    )

    db.commit()
    db.refresh(primary)
    return primary

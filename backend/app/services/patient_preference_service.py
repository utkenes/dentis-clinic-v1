from typing import Optional
from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from app.models.patient import Patient
from app.models.patient_preference import PatientPreference
from app.models.user import User
from app.schemas.patient_preference import PatientPreferenceUpdate
from app.services import audit_service


def get_patient_preference(db: Session, patient: Patient) -> PatientPreference:
    """
    Returns the PatientPreference for the patient. If no record exists, creates a default one.
    """
    pref = db.query(PatientPreference).filter(PatientPreference.patient_id == patient.id).first()
    if not pref:
        pref = PatientPreference(
            patient_id=patient.id,
            clinic_id=patient.clinic_id,
            email_enabled=True,
            sms_enabled=True,
            in_app_enabled=True,
            appointment_reminders_enabled=True,
        )
        db.add(pref)
        db.flush()
    return pref


def update_patient_preference(
    db: Session,
    patient: Patient,
    update_data: PatientPreferenceUpdate,
    actor_user: User,
) -> PatientPreference:
    """
    Updates patient preferences and records an audit log entry in the SAME database transaction.
    """
    pref = get_patient_preference(db, patient)

    old_values = {
        "email_enabled": pref.email_enabled,
        "sms_enabled": pref.sms_enabled,
        "in_app_enabled": pref.in_app_enabled,
        "appointment_reminders_enabled": pref.appointment_reminders_enabled,
    }

    update_dict = update_data.model_dump(exclude_unset=True)
    for field, value in update_dict.items():
        if value is not None:
            setattr(pref, field, value)

    new_values = {
        "email_enabled": pref.email_enabled,
        "sms_enabled": pref.sms_enabled,
        "in_app_enabled": pref.in_app_enabled,
        "appointment_reminders_enabled": pref.appointment_reminders_enabled,
    }

    # Audit integration inside the same transaction
    audit_service.log_audit(
        db=db,
        clinic_id=patient.clinic_id,
        actor_user=actor_user,
        action="PATIENT_PREFERENCE_UPDATE",
        entity_type="patient_preference",
        entity_id=pref.id,
        old_values=old_values,
        new_values=new_values,
    )

    db.commit()
    db.refresh(pref)
    return pref

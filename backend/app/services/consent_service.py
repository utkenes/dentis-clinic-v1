from datetime import datetime, timezone
from typing import List, Optional, Any

from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from app.models.consent import ConsentTemplate, PatientConsent, ConsentStatus, ConsentType
from app.models.patient import Patient
from app.models.user import User, UserRole

from app.services import audit_service


def create_consent_template(
    db: Session,
    clinic_id: int,
    name: str,
    consent_type: ConsentType,
    content: str,
    actor_user: User,
) -> ConsentTemplate:
    """
    Creates a new consent form template (version = 1).
    """
    template = ConsentTemplate(
        clinic_id=clinic_id,
        name=name.strip(),
        consent_type=consent_type,
        content=content.strip(),
        version=1,
        is_active=True,
    )
    db.add(template)
    db.flush()

    audit_service.log_audit(
        db=db,
        clinic_id=clinic_id,
        actor_user=actor_user,
        action="CONSENT_TEMPLATE_CREATED",
        entity_type="consent_template",
        entity_id=template.id,
        new_values={"name": name, "consent_type": consent_type.value, "version": 1}
    )

    db.commit()
    db.refresh(template)
    return template


def update_consent_template(
    db: Session,
    clinic_id: int,
    template_id: int,
    actor_user: User,
    name: Optional[str] = None,
    consent_type: Optional[ConsentType] = None,
    content: Optional[str] = None,
    is_active: Optional[bool] = None,
) -> ConsentTemplate:
    """
    Updates consent template. If content changes, increments version number.
    Existing signed patient consent snapshots remain untouched.
    """
    template = db.query(ConsentTemplate).filter(
        ConsentTemplate.id == template_id,
        ConsentTemplate.clinic_id == clinic_id
    ).with_for_update().first()

    if not template:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Onam şablonu bulunamadı.")

    old_version = template.version
    if content and content.strip() != template.content:
        template.content = content.strip()
        template.version += 1

    if name:
        template.name = name.strip()
    if consent_type:
        template.consent_type = consent_type
    if is_active is not None:
        template.is_active = is_active

    audit_service.log_audit(
        db=db,
        clinic_id=clinic_id,
        actor_user=actor_user,
        action="CONSENT_TEMPLATE_UPDATED",
        entity_type="consent_template",
        entity_id=template.id,
        old_values={"version": old_version},
        new_values={"version": template.version, "is_active": template.is_active}
    )

    db.commit()
    db.refresh(template)
    return template


def issue_patient_consent(
    db: Session,
    clinic_id: int,
    patient_id: int,
    template_id: int,
    actor_user: User,
    appointment_id: Optional[int] = None,
) -> PatientConsent:
    """
    Issues a consent form to a patient by capturing an IMMUTABLE content snapshot
    of the template at its current version.
    """
    template = db.query(ConsentTemplate).filter(
        ConsentTemplate.id == template_id,
        ConsentTemplate.clinic_id == clinic_id,
        ConsentTemplate.is_active == True,
    ).first()

    if not template:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Aktif onam şablonu bulunamadı.")

    patient = db.query(Patient).filter(Patient.id == patient_id, Patient.clinic_id == clinic_id).first()
    if not patient:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Hasta bulunamadı.")

    consent = PatientConsent(
        clinic_id=clinic_id,
        patient_id=patient_id,
        appointment_id=appointment_id,
        template_id=template.id,
        template_version=template.version,
        content_snapshot=template.content,
        status=ConsentStatus.PENDING,
        patient_name_snapshot=f"{patient.first_name} {patient.last_name}",
    )
    db.add(consent)
    db.flush()

    audit_service.log_audit(
        db=db,
        clinic_id=clinic_id,
        actor_user=actor_user,
        action="PATIENT_CONSENT_ISSUED",
        entity_type="patient_consent",
        entity_id=consent.id,
        new_values={"template_id": template.id, "version": template.version, "patient_id": patient_id}
    )

    db.commit()
    db.refresh(consent)
    return consent


def record_consent_decision(
    db: Session,
    clinic_id: int,
    consent_id: int,
    status_decision: ConsentStatus,
    actor_user: User,
    patient_name_snapshot: Optional[str] = None,
    decision_metadata: Optional[str] = None,
) -> PatientConsent:
    """
    Records patient decision (ACCEPTED or DECLINED).
    Once decided, consent state is immutable.
    """
    consent = db.query(PatientConsent).filter(
        PatientConsent.id == consent_id,
        PatientConsent.clinic_id == clinic_id
    ).with_for_update().first()

    if not consent:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Onam kaydı bulunamadı.")

    if actor_user and actor_user.role == UserRole.PATIENT:
        patient = db.query(Patient).filter(Patient.id == consent.patient_id).first()
        if not patient or patient.user_id != actor_user.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Başka bir hastanın onam formuna yanıt veremezsiniz.")

    if consent.status in [ConsentStatus.ACCEPTED, ConsentStatus.DECLINED]:

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Bu onam formu zaten sonuçlandırılmıştır (Mevcut durum: {consent.status.value})."
        )

    now_utc = datetime.now(timezone.utc)
    consent.status = status_decision
    consent.accepted_by_user_id = actor_user.id
    if patient_name_snapshot:
        consent.patient_name_snapshot = patient_name_snapshot.strip()
    if decision_metadata:
        consent.decision_metadata = decision_metadata.strip()

    if status_decision == ConsentStatus.ACCEPTED:
        consent.accepted_at = now_utc
    elif status_decision == ConsentStatus.DECLINED:
        consent.declined_at = now_utc

    audit_service.log_audit(
        db=db,
        clinic_id=clinic_id,
        actor_user=actor_user,
        action=f"PATIENT_CONSENT_{status_decision.value}",
        entity_type="patient_consent",
        entity_id=consent.id,
        new_values={"status": status_decision.value, "timestamp": now_utc.isoformat()}
    )

    db.commit()
    db.refresh(consent)
    return consent


def assign_consent_to_patient(
    db: Session,
    actor_user: User,
    patient_id: int,
    data: Optional[Any] = None,
    clinic_id: Optional[int] = None,
    template_id: Optional[int] = None,
    appointment_id: Optional[int] = None,
) -> PatientConsent:
    c_id = clinic_id if clinic_id is not None else actor_user.clinic_id
    t_id = template_id if template_id is not None else (data.template_id if data else None)
    app_id = appointment_id if appointment_id is not None else (getattr(data, "appointment_id", None) if data else None)
    return issue_patient_consent(
        db=db,
        clinic_id=c_id,
        patient_id=patient_id,
        template_id=t_id,
        actor_user=actor_user,
        appointment_id=app_id,
    )


issue_consent_to_patient = issue_patient_consent


def get_patient_consents(
    db: Session,
    patient: Optional[Patient] = None,
    request_user: Optional[User] = None,
    patient_id: Optional[int] = None,
    status: Optional[ConsentStatus] = None,
    **kwargs,
) -> List[PatientConsent]:
    user = request_user
    c_id = patient.clinic_id if patient else (user.clinic_id if user else 1)

    if patient:
        p_id = patient.id
    elif user and user.role == UserRole.PATIENT:
        pat = db.query(Patient).filter(Patient.user_id == user.id, Patient.clinic_id == c_id).first()
        p_id = pat.id if pat else None
    else:
        p_id = patient_id

    query = db.query(PatientConsent).filter(PatientConsent.clinic_id == c_id)
    if p_id is not None:
        query = query.filter(PatientConsent.patient_id == p_id)
    if status is not None:
        query = query.filter(PatientConsent.status == status)

    return query.order_by(PatientConsent.created_at.desc()).all()



import json

def respond_to_consent(
    db: Session,
    consent_id: int,
    status_decision: Optional[ConsentStatus] = None,
    actor_user: Optional[User] = None,
    request_user: Optional[User] = None,
    clinic_id: Optional[int] = None,
    patient_name_snapshot: Optional[str] = None,
    decision_metadata: Optional[str] = None,
    data: Optional[Any] = None,
    **kwargs,
) -> PatientConsent:
    user = actor_user or request_user
    c_id = clinic_id if clinic_id is not None else (user.clinic_id if user else 1)

    action_val = getattr(data, "action", None) if data else kwargs.get("action")
    if action_val:
        status_val = ConsentStatus.ACCEPTED if str(action_val).upper() == "ACCEPT" else ConsentStatus.DECLINED
    else:
        status_val = status_decision or kwargs.get("status") or ConsentStatus.ACCEPTED

    p_name = patient_name_snapshot or (getattr(data, "patient_name_snapshot", None) if data else None)
    meta = decision_metadata or (getattr(data, "decision_metadata", None) if data else None)
    if not meta:
        meta_dict = {
            "action": action_val or status_val.value,
            "accepted_by_email": user.email if user else None,
        }
        if kwargs.get("user_agent"):
            meta_dict["user_agent"] = kwargs["user_agent"]
        if kwargs.get("ip_address"):
            meta_dict["ip_address"] = kwargs["ip_address"]
        meta = json.dumps(meta_dict)




    return record_consent_decision(
        db=db,
        clinic_id=c_id,
        consent_id=consent_id,
        status_decision=status_val,
        actor_user=user,
        patient_name_snapshot=p_name,
        decision_metadata=meta,
    )






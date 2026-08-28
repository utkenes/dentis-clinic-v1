import json
from typing import Optional, List, Dict, Any
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from app.models.user import User, UserRole
from app.models.patient import Patient
from app.models.consent import ConsentTemplate, PatientConsent, ConsentType, ConsentStatus
from app.schemas.phase13 import (
    ConsentTemplateCreate,
    ConsentTemplateUpdate,
    PatientConsentAssign,
    PatientConsentRespond,
)
from app.services import audit_service, notification_service


# ==========================================
# 1. CONSENT TEMPLATES (ADMIN)
# ==========================================

def create_consent_template(db: Session, admin_user: User, data: ConsentTemplateCreate) -> ConsentTemplate:
    template = ConsentTemplate(
        clinic_id=admin_user.clinic_id,
        name=data.name.strip(),
        consent_type=data.consent_type,
        content=data.content.strip(),
        version=1,
        is_active=True,
    )
    db.add(template)
    db.flush()

    audit_service.log_audit(
        db=db,
        clinic_id=admin_user.clinic_id,
        actor_user=admin_user,
        action="CONSENT_TEMPLATE_CREATE",
        entity_type="CONSENT_TEMPLATE",
        entity_id=template.id,
        new_values={"name": template.name, "consent_type": template.consent_type.value, "version": 1},
    )

    db.commit()
    db.refresh(template)
    return template


def get_consent_templates(db: Session, clinic_id: int, active_only: bool = True) -> List[ConsentTemplate]:
    query = db.query(ConsentTemplate).filter(ConsentTemplate.clinic_id == clinic_id)
    if active_only:
        query = query.filter(ConsentTemplate.is_active == True)
    return query.order_by(ConsentTemplate.created_at.desc()).all()


def update_consent_template(
    db: Session, admin_user: User, template_id: int, data: ConsentTemplateUpdate
) -> ConsentTemplate:
    template = db.query(ConsentTemplate).filter(
        ConsentTemplate.id == template_id,
        ConsentTemplate.clinic_id == admin_user.clinic_id,
    ).first()

    if not template:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Rıza şablonu bulunamadı.")

    old_values = {"name": template.name, "version": template.version, "is_active": template.is_active}

    if data.name is not None:
        template.name = data.name.strip()
    if data.is_active is not None:
        template.is_active = data.is_active
    if data.content is not None and data.content.strip() != template.content:
        template.content = data.content.strip()
        template.version += 1  # Bump version when content changes

    db.flush()

    audit_service.log_audit(
        db=db,
        clinic_id=admin_user.clinic_id,
        actor_user=admin_user,
        action="CONSENT_TEMPLATE_UPDATE",
        entity_type="CONSENT_TEMPLATE",
        entity_id=template.id,
        old_values=old_values,
        new_values={"name": template.name, "version": template.version, "is_active": template.is_active},
    )

    db.commit()
    db.refresh(template)
    return template


# ==========================================
# 2. PATIENT CONSENTS (ASSIGNMENT & RESPONSE)
# ==========================================

def assign_consent_to_patient(
    db: Session,
    actor_user: User,
    patient_id: int,
    data: PatientConsentAssign,
) -> PatientConsent:
    patient = db.query(Patient).filter(
        Patient.id == patient_id,
        Patient.clinic_id == actor_user.clinic_id,
    ).first()

    if not patient:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Hasta bulunamadı.")

    template = db.query(ConsentTemplate).filter(
        ConsentTemplate.id == data.template_id,
        ConsentTemplate.clinic_id == actor_user.clinic_id,
        ConsentTemplate.is_active == True,
    ).first()

    if not template:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Aktif rıza şablonu bulunamadı.")

    patient_consent = PatientConsent(
        clinic_id=actor_user.clinic_id,
        patient_id=patient.id,
        appointment_id=data.appointment_id,
        template_id=template.id,
        template_version=template.version,
        content_snapshot=template.content,
        status=ConsentStatus.PENDING,
    )
    db.add(patient_consent)
    db.flush()

    audit_service.log_audit(
        db=db,
        clinic_id=actor_user.clinic_id,
        actor_user=actor_user,
        action="CONSENT_ASSIGNED",
        entity_type="PATIENT_CONSENT",
        entity_id=patient_consent.id,
        new_values={"patient_id": patient.id, "template_id": template.id, "template_version": template.version},
    )

    # Patient Notification with deterministic event key
    try:
        event_key = f"appointment:{data.appointment_id or 0}:consent_assigned:{template.id}"
        notification_service.create_patient_notification(
            db=db,
            clinic_id=actor_user.clinic_id,
            patient_id=patient.id,
            title="Yeni Rıza Formu Onayınız Bekleniyor",
            message=f"'{template.name}' başlıklı onam formunu inceleyip onaylamanız gerekmektedir.",
            channel="IN_APP",
            event_key=event_key,
        )
    except Exception:
        pass

    db.commit()
    db.refresh(patient_consent)
    return patient_consent


def get_patient_consents(
    db: Session,
    request_user: User,
    target_patient_id: Optional[int] = None,
    status_filter: Optional[str] = None,
) -> List[PatientConsent]:
    query = db.query(PatientConsent).filter(PatientConsent.clinic_id == request_user.clinic_id)

    if request_user.role == UserRole.PATIENT:
        patient = db.query(Patient).filter(Patient.user_id == request_user.id, Patient.clinic_id == request_user.clinic_id).first()
        if not patient:
            return []
        query = query.filter(PatientConsent.patient_id == patient.id)
    elif target_patient_id:
        query = query.filter(PatientConsent.patient_id == target_patient_id)

    if status_filter:
        query = query.filter(PatientConsent.status == status_filter)

    return query.order_by(PatientConsent.created_at.desc()).all()


def respond_to_consent(
    db: Session,
    request_user: User,
    consent_id: int,
    data: PatientConsentRespond,
    user_agent: Optional[str] = None,
    ip_address: Optional[str] = None,
) -> PatientConsent:
    patient_consent = db.query(PatientConsent).filter(
        PatientConsent.id == consent_id,
        PatientConsent.clinic_id == request_user.clinic_id,
    ).first()

    if not patient_consent:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Rıza kaydı bulunamadı.")

    # Ownership check
    if request_user.role == UserRole.PATIENT:
        patient = db.query(Patient).filter(Patient.user_id == request_user.id, Patient.clinic_id == request_user.clinic_id).first()
        if not patient or patient_consent.patient_id != patient.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Bu rıza formuna yanıt verme yetkiniz yoktur.")

    if patient_consent.status in (ConsentStatus.ACCEPTED, ConsentStatus.DECLINED):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Bu rıza formu zaten yanıtlanmıştır ({patient_consent.status.value}). İmzalanmış form değiştirilemez.",
        )

    action_upper = data.action.upper()
    now = datetime.now(timezone.utc)

    decision_metadata_dict = {
        "action": action_upper,
        "timestamp": now.isoformat(),
        "user_agent": user_agent,
        "ip_address": ip_address,
        "accepted_by_user_id": request_user.id,
        "accepted_by_email": request_user.email,
        "patient_name_snapshot": data.patient_name_snapshot,
    }

    patient_consent.accepted_by_user_id = request_user.id
    patient_consent.patient_name_snapshot = data.patient_name_snapshot or f"{request_user.email}"
    patient_consent.decision_metadata = json.dumps(decision_metadata_dict, ensure_ascii=False)

    if action_upper == "ACCEPT":
        patient_consent.status = ConsentStatus.ACCEPTED
        patient_consent.accepted_at = now
        audit_action = "CONSENT_ACCEPTED"
    elif action_upper == "DECLINE":
        patient_consent.status = ConsentStatus.DECLINED
        patient_consent.declined_at = now
        audit_action = "CONSENT_DECLINED"
    else:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Geçersiz işlem tipi. ACCEPT veya DECLINE seçiniz.")

    db.flush()

    audit_service.log_audit(
        db=db,
        clinic_id=request_user.clinic_id,
        actor_user=request_user,
        action=audit_action,
        entity_type="PATIENT_CONSENT",
        entity_id=patient_consent.id,
        new_values={"status": patient_consent.status.value, "template_id": patient_consent.template_id},
    )

    db.commit()
    db.refresh(patient_consent)
    return patient_consent

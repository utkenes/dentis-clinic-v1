from typing import List, Optional, Any
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import veritabani_oturumu_al
from app.api.deps import mevcut_personel_getir, mevcut_personel_veya_doktor_getir, hasta_erisimini_dogrula, get_user_clinic_id


from app.models.user import User
from app.models.consent import ConsentTemplate, PatientConsent
from app.schemas.consent import (
    ConsentTemplateCreate,
    ConsentTemplateUpdate,
    ConsentTemplateResponse,
    IssueConsentRequest,
    ConsentDecisionRequest,
    PatientConsentResponse,
)
from app.services import consent_service

router = APIRouter()


# --- TEMPLATES ---

@router.get("/templates", response_model=List[ConsentTemplateResponse])
def onam_sablonlarini_listele(
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_personel: User = Depends(mevcut_personel_veya_doktor_getir),
) -> Any:
    return db.query(ConsentTemplate).filter(
        ConsentTemplate.clinic_id == get_user_clinic_id(mevcut_personel, db)
    ).order_by(ConsentTemplate.id.desc()).all()


@router.post("/templates", response_model=ConsentTemplateResponse, status_code=status.HTTP_201_CREATED)
def onam_sabloni_olustur(
    template_in: ConsentTemplateCreate,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_personel: User = Depends(mevcut_personel_veya_doktor_getir),
) -> Any:
    return consent_service.create_consent_template(
        db=db,
        clinic_id=get_user_clinic_id(mevcut_personel, db),
        name=template_in.name,
        consent_type=template_in.consent_type,
        content=template_in.content,
        actor_user=mevcut_personel,
    )


@router.patch("/templates/{template_id}", response_model=ConsentTemplateResponse)
def onam_sabloni_guncelle(
    template_id: int,
    template_in: ConsentTemplateUpdate,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_personel: User = Depends(mevcut_personel_veya_doktor_getir),
) -> Any:
    return consent_service.update_consent_template(
        db=db,
        clinic_id=get_user_clinic_id(mevcut_personel, db),
        template_id=template_id,
        actor_user=mevcut_personel,
        name=template_in.name,
        consent_type=template_in.consent_type,
        content=template_in.content,
        is_active=template_in.is_active,
    )


# --- ISSUED PATIENT CONSENTS ---

@router.post("/issue", response_model=PatientConsentResponse, status_code=status.HTTP_201_CREATED)
def hastaya_onam_duzenle(
    issue_in: IssueConsentRequest,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_personel: User = Depends(mevcut_personel_veya_doktor_getir),
) -> Any:
    hasta_erisimini_dogrula(issue_in.patient_id, db, mevcut_personel)
    return consent_service.issue_patient_consent(
        db=db,
        clinic_id=get_user_clinic_id(mevcut_personel, db),
        patient_id=issue_in.patient_id,
        template_id=issue_in.template_id,
        actor_user=mevcut_personel,
        appointment_id=issue_in.appointment_id,
    )


@router.get("/patient/{patient_id}", response_model=List[PatientConsentResponse])
def hasta_onamlarini_listele(
    patient_id: int,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_personel: User = Depends(mevcut_personel_veya_doktor_getir),
) -> Any:
    hasta_erisimini_dogrula(patient_id, db, mevcut_personel)
    return db.query(PatientConsent).filter(
        PatientConsent.clinic_id == get_user_clinic_id(mevcut_personel, db),
        PatientConsent.patient_id == patient_id,
    ).order_by(PatientConsent.id.desc()).all()


@router.post("/{consent_id}/decision", response_model=PatientConsentResponse)
def onam_karari_kaydet(
    consent_id: int,
    decision_in: ConsentDecisionRequest,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_personel: User = Depends(mevcut_personel_veya_doktor_getir),
) -> Any:
    return consent_service.record_consent_decision(
        db=db,
        clinic_id=get_user_clinic_id(mevcut_personel, db),
        consent_id=consent_id,
        status_decision=decision_in.status,
        actor_user=mevcut_personel,
        patient_name_snapshot=decision_in.patient_name_snapshot,
        decision_metadata=decision_in.decision_metadata,
    )

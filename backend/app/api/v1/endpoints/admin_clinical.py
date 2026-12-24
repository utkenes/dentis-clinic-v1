from typing import List, Any
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import veritabani_oturumu_al
from app.api.deps import mevcut_personel_getir, mevcut_personel_veya_doktor_getir, hasta_erisimini_dogrula, get_user_clinic_id


from app.models.user import User
from app.schemas.clinical import (
    ClinicalRecordResponse,
    ToothFindingCreate,
    ToothFindingUpdate,
    ToothFindingResponse,
    TreatmentPlanCreate,
    TreatmentPlanUpdate,
    TreatmentPlanResponse,
    TreatmentPlanItemCreate,
    TreatmentPlanItemUpdate,
    TreatmentPlanItemResponse,
    ClinicalProcedureCreate,
    ClinicalProcedureResponse,
    ClinicalNoteCreate,
    ClinicalNoteUpdate,
    ClinicalNoteResponse,
    ClinicalNoteAmendmentCreate,
    ClinicalNoteAmendmentResponse,
    ClinicalHistoryResponse,
)
from app.services import clinical_service, clinical_note_service

router = APIRouter()


# --- CLINICAL RECORD & ODONTOGRAM ---

@router.get("/{patient_id}/clinical-record", response_model=ClinicalRecordResponse)
def klinik_kaydi_getir(
    patient_id: int,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_personel: User = Depends(mevcut_personel_veya_doktor_getir),
) -> Any:
    hasta_erisimini_dogrula(patient_id, db, mevcut_personel)
    return clinical_service.get_or_create_clinical_record(db, mevcut_personel.clinic_id, patient_id)


@router.get("/{patient_id}/odontogram", response_model=List[ToothFindingResponse])
def odontogram_bulgularini_getir(
    patient_id: int,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_personel: User = Depends(mevcut_personel_veya_doktor_getir),
) -> Any:
    hasta_erisimini_dogrula(patient_id, db, mevcut_personel)
    return clinical_service.get_odontogram_findings(db, mevcud_clinic_id(mevcut_personel), patient_id)


@router.post("/{patient_id}/odontogram/findings", response_model=ToothFindingResponse, status_code=status.HTTP_201_CREATED)
def odontogram_bulgu_ekle(
    patient_id: int,
    finding_in: ToothFindingCreate,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_personel: User = Depends(mevcut_personel_veya_doktor_getir),
) -> Any:
    hasta_erisimini_dogrula(patient_id, db, mevcut_personel)
    return clinical_service.create_tooth_finding(db, mevcud_clinic_id(mevcut_personel), patient_id, finding_in, mevcut_personel)


@router.patch("/{patient_id}/odontogram/findings/{finding_id}", response_model=ToothFindingResponse)
def odontogram_bulgu_guncelle(
    patient_id: int,
    finding_id: int,
    finding_in: ToothFindingUpdate,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_personel: User = Depends(mevcut_personel_veya_doktor_getir),
) -> Any:
    hasta_erisimini_dogrula(patient_id, db, mevcut_personel)
    return clinical_service.update_tooth_finding(db, mevcud_clinic_id(mevcut_personel), patient_id, finding_id, finding_in, mevcut_personel)


@router.delete("/{patient_id}/odontogram/findings/{finding_id}", status_code=status.HTTP_204_NO_CONTENT)
def odontogram_bulgu_sil(
    patient_id: int,
    finding_id: int,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_personel: User = Depends(mevcut_personel_veya_doktor_getir),
) -> None:
    hasta_erisimini_dogrula(patient_id, db, mevcut_personel)
    clinical_service.delete_tooth_finding(db, mevcud_clinic_id(mevcut_personel), patient_id, finding_id, mevcut_personel)


# --- TREATMENT PLANS ---

@router.get("/{patient_id}/treatment-plans", response_model=List[TreatmentPlanResponse])
def tedavi_planlarini_getir(
    patient_id: int,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_personel: User = Depends(mevcut_personel_veya_doktor_getir),
) -> Any:
    hasta_erisimini_dogrula(patient_id, db, mevcut_personel)
    return clinical_service.get_treatment_plans(db, mevcud_clinic_id(mevcut_personel), patient_id)


@router.post("/{patient_id}/treatment-plans", response_model=TreatmentPlanResponse, status_code=status.HTTP_201_CREATED)
def tedavi_plani_olustur(
    patient_id: int,
    plan_in: TreatmentPlanCreate,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_personel: User = Depends(mevcut_personel_veya_doktor_getir),
) -> Any:
    hasta_erisimini_dogrula(patient_id, db, mevcut_personel)
    return clinical_service.create_treatment_plan(db, mevcud_clinic_id(mevcut_personel), patient_id, plan_in, mevcut_personel)


@router.get("/{patient_id}/treatment-plans/{plan_id}", response_model=TreatmentPlanResponse)
def tedavi_plani_detay_getir(
    patient_id: int,
    plan_id: int,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_personel: User = Depends(mevcut_personel_veya_doktor_getir),
) -> Any:
    hasta_erisimini_dogrula(patient_id, db, mevcut_personel)
    return clinical_service.get_treatment_plan_by_id(db, mevcud_clinic_id(mevcut_personel), patient_id, plan_id)


@router.patch("/{patient_id}/treatment-plans/{plan_id}", response_model=TreatmentPlanResponse)
def tedavi_plani_guncelle(
    patient_id: int,
    plan_id: int,
    plan_in: TreatmentPlanUpdate,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_personel: User = Depends(mevcut_personel_veya_doktor_getir),
) -> Any:
    hasta_erisimini_dogrula(patient_id, db, mevcut_personel)
    return clinical_service.update_treatment_plan(db, mevcud_clinic_id(mevcut_personel), patient_id, plan_id, plan_in, mevcut_personel)


@router.post("/{patient_id}/treatment-plans/{plan_id}/items", response_model=TreatmentPlanItemResponse, status_code=status.HTTP_201_CREATED)
def tedavi_plani_kalemi_ekle(
    patient_id: int,
    plan_id: int,
    item_in: TreatmentPlanItemCreate,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_personel: User = Depends(mevcut_personel_veya_doktor_getir),
) -> Any:
    hasta_erisimini_dogrula(patient_id, db, mevcut_personel)
    return clinical_service.add_treatment_plan_item(db, mevcud_clinic_id(mevcut_personel), patient_id, plan_id, item_in, mevcut_personel)


@router.patch("/{patient_id}/treatment-plans/{plan_id}/items/{item_id}", response_model=TreatmentPlanItemResponse)
def tedavi_plani_kalemi_guncelle(
    patient_id: int,
    plan_id: int,
    item_id: int,
    item_in: TreatmentPlanItemUpdate,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_personel: User = Depends(mevcut_personel_veya_doktor_getir),
) -> Any:
    hasta_erisimini_dogrula(patient_id, db, mevcut_personel)
    return clinical_service.update_treatment_plan_item(db, mevcud_clinic_id(mevcut_personel), patient_id, plan_id, item_id, item_in, mevcut_personel)


@router.delete("/{patient_id}/treatment-plans/{plan_id}/items/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def tedavi_plani_kalemi_sil(
    patient_id: int,
    plan_id: int,
    item_id: int,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_personel: User = Depends(mevcut_personel_veya_doktor_getir),
) -> None:
    hasta_erisimini_dogrula(patient_id, db, mevcut_personel)
    clinical_service.delete_treatment_plan_item(db, mevcud_clinic_id(mevcut_personel), patient_id, plan_id, item_id, mevcut_personel)


# --- CLINICAL PROCEDURES ---

@router.get("/{patient_id}/procedures", response_model=List[ClinicalProcedureResponse])
def yapilan_islemleri_getir(
    patient_id: int,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_personel: User = Depends(mevcut_personel_veya_doktor_getir),
) -> Any:
    hasta_erisimini_dogrula(patient_id, db, mevcut_personel)
    return clinical_service.get_clinical_procedures(db, mevcud_clinic_id(mevcut_personel), patient_id)


@router.post("/{patient_id}/procedures", response_model=ClinicalProcedureResponse, status_code=status.HTTP_201_CREATED)
def yapilan_islem_kaydet(
    patient_id: int,
    procedure_in: ClinicalProcedureCreate,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_personel: User = Depends(mevcut_personel_veya_doktor_getir),
) -> Any:
    hasta_erisimini_dogrula(patient_id, db, mevcut_personel)
    return clinical_service.record_clinical_procedure(db, mevcud_clinic_id(mevcut_personel), patient_id, procedure_in, mevcut_personel)


# --- CLINICAL NOTES ---

@router.get("/{patient_id}/clinical-notes", response_model=List[ClinicalNoteResponse])
def klinik_notlari_getir(
    patient_id: int,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_personel: User = Depends(mevcut_personel_veya_doktor_getir),
) -> Any:
    hasta_erisimini_dogrula(patient_id, db, mevcut_personel)
    return clinical_service.get_clinical_notes(db, mevcud_clinic_id(mevcut_personel), patient_id)


@router.post("/{patient_id}/clinical-notes", response_model=ClinicalNoteResponse, status_code=status.HTTP_201_CREATED)
def klinik_not_ekle(
    patient_id: int,
    note_in: ClinicalNoteCreate,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_personel: User = Depends(mevcut_personel_veya_doktor_getir),
) -> Any:
    hasta_erisimini_dogrula(patient_id, db, mevcut_personel)
    return clinical_service.create_clinical_note(db, mevcud_clinic_id(mevcut_personel), patient_id, note_in, mevcut_personel)


@router.patch("/{patient_id}/clinical-notes/{note_id}", response_model=ClinicalNoteResponse)
def klinik_not_guncelle(
    patient_id: int,
    note_id: int,
    note_in: ClinicalNoteUpdate,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_personel: User = Depends(mevcut_personel_veya_doktor_getir),
) -> Any:
    hasta_erisimini_dogrula(patient_id, db, mevcut_personel)
    return clinical_note_service.update_clinical_note(
        db=db,
        clinic_id=mevcud_clinic_id(mevcut_personel),
        note_id=note_id,
        author_user=mevcut_personel,
        note_type=note_in.note_type.value if note_in.note_type else None,
        content=note_in.content,
    )


@router.post("/{patient_id}/clinical-notes/{note_id}/finalize", response_model=ClinicalNoteResponse)
def klinik_not_kesinlestir(
    patient_id: int,
    note_id: int,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_personel: User = Depends(mevcut_personel_veya_doktor_getir),
) -> Any:
    hasta_erisimini_dogrula(patient_id, db, mevcut_personel)
    return clinical_note_service.finalize_clinical_note(
        db=db,
        clinic_id=mevcud_clinic_id(mevcut_personel),
        note_id=note_id,
        actor_user=mevcut_personel,
    )


@router.post("/{patient_id}/clinical-notes/{note_id}/amendments", response_model=ClinicalNoteAmendmentResponse, status_code=status.HTTP_201_CREATED)
def klinik_not_zeyilname_ekle(
    patient_id: int,
    note_id: int,
    amendment_in: ClinicalNoteAmendmentCreate,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_personel: User = Depends(mevcut_personel_veya_doktor_getir),
) -> Any:
    hasta_erisimini_dogrula(patient_id, db, mevcut_personel)
    return clinical_note_service.create_clinical_note_amendment(
        db=db,
        clinic_id=mevcud_clinic_id(mevcut_personel),
        note_id=note_id,
        actor_user=mevcut_personel,
        content=amendment_in.content,
        reason=amendment_in.reason,
    )


# --- CLINICAL HISTORY ---

@router.get("/{patient_id}/clinical-history", response_model=ClinicalHistoryResponse)
def klinik_gecmisi_getir(
    patient_id: int,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_personel: User = Depends(mevcut_personel_veya_doktor_getir),
) -> Any:
    hasta_erisimini_dogrula(patient_id, db, mevcut_personel)
    return clinical_service.get_clinical_history(db, mevcud_clinic_id(mevcut_personel), patient_id)


def mevcud_clinic_id(user: User) -> int:
    if user.clinic_id is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Kullanıcı bir kliniğe atanmamış.")
    return user.clinic_id



# --- CLINICAL HISTORY ---

@router.get("/{patient_id}/clinical-history", response_model=ClinicalHistoryResponse)
def klinik_gecmisi_getir(
    patient_id: int,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_personel: User = Depends(mevcut_personel_veya_doktor_getir),
) -> Any:
    hasta_erisimini_dogrula(patient_id, db, mevcut_personel)
    return clinical_service.get_clinical_history(db, mevcud_clinic_id(mevcut_personel), patient_id)


def mevcud_clinic_id(user: User, db: Session = None) -> int:
    cid = get_user_clinic_id(user, db)
    if cid is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Kullanıcı bir kliniğe atanmamış.")
    return cid


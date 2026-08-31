from typing import List
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.db.session import veritabani_oturumu_al
from app.api.deps import mevcut_doktor_getir, mevcut_kullaniciyi_getir
from app.models.doctor import Doctor
from app.models.user import User
from app.schemas.instruction import (
    PatientInstructionCreateInput,
    PatientInstructionResponse,
    InstructionTemplateResponse,
)
from app.services import instruction_service

router = APIRouter()


@router.get("/instruction-templates", response_model=List[InstructionTemplateResponse])
def doktor_sablonlari_listele(
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_doktor: Doctor = Depends(mevcut_doktor_getir),
):
    """
    Doktorun kullanabileceği aktif bakım talimatı şablonlarını getirir.
    """
    return instruction_service.list_instruction_templates(
        db=db,
        clinic_id=mevcut_doktor.clinic_id,
        active_only=True,
    )


@router.post("/patients/{patient_id}/instructions", response_model=PatientInstructionResponse, status_code=status.HTTP_201_CREATED)
def hastaya_talimat_tanimla(
    patient_id: int,
    input_data: PatientInstructionCreateInput,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_doktor: Doctor = Depends(mevcut_doktor_getir),
    mevcut_kullanici: User = Depends(mevcut_kullaniciyi_getir),
):
    """
    Doktor hastaya tedavi sonrası bakım talimatı tanımlar (content_snapshot ile saklanır).
    """
    return instruction_service.issue_patient_instruction(
        db=db,
        doctor=mevcut_doktor,
        patient_id=patient_id,
        input_data=input_data,
        actor_user=mevcut_kullanici,
    )


@router.get("/patients/{patient_id}/instructions", response_model=List[PatientInstructionResponse])
def hasta_talimatlarini_listele(
    patient_id: int,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_doktor: Doctor = Depends(mevcut_doktor_getir),
):
    """
    Hastaya verilmiş tüm bakım talimatlarını getirir.
    """
    return instruction_service.get_patient_instructions(
        db=db,
        clinic_id=mevcut_doktor.clinic_id,
        patient_id=patient_id,
    )

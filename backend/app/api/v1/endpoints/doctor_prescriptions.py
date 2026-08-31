from typing import List, Optional
from fastapi import APIRouter, Depends, Query, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import veritabani_oturumu_al
from app.api.deps import mevcut_doktor_getir, mevcut_kullaniciyi_getir
from app.models.doctor import Doctor
from app.models.user import User
from app.models.prescription import PrescriptionStatus
from app.schemas.prescription import (
    PrescriptionCreateInput,
    PrescriptionUpdateInput,
    PrescriptionResponse,
)
from app.services import prescription_service

router = APIRouter()


@router.post("/patients/{patient_id}/prescriptions", response_model=PrescriptionResponse, status_code=status.HTTP_201_CREATED)
def recete_olustur(
    patient_id: int,
    input_data: PrescriptionCreateInput,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_doktor: Doctor = Depends(mevcut_doktor_getir),
    mevcut_kullanici: User = Depends(mevcut_kullaniciyi_getir),
):
    """
    Doktor hasta için DRAFT reçete oluşturur.
    """
    return prescription_service.create_draft_prescription(
        db=db,
        doctor=mevcut_doktor,
        patient_id=patient_id,
        input_data=input_data,
        actor_user=mevcut_kullanici,
    )


@router.get("/patients/{patient_id}/prescriptions", response_model=List[PrescriptionResponse])
def hasta_recetelerini_listele(
    patient_id: int,
    status_filter: Optional[PrescriptionStatus] = Query(None),
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_doktor: Doctor = Depends(mevcut_doktor_getir),
):
    """
    Doktor hastaya ait reçeteleri listeler.
    """
    return prescription_service.get_patient_prescriptions(
        db=db,
        clinic_id=mevcut_doktor.clinic_id,
        patient_id=patient_id,
        status_filter=status_filter,
        is_patient_user=False,
    )


@router.patch("/prescriptions/{prescription_id}", response_model=PrescriptionResponse)
def taslak_recete_guncelle(
    prescription_id: int,
    input_data: PrescriptionUpdateInput,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_doktor: Doctor = Depends(mevcut_doktor_getir),
    mevcut_kullanici: User = Depends(mevcut_kullaniciyi_getir),
):
    """
    DRAFT durumundaki reçeteyi günceller. ISSUED/CANCELLED durumunda HTTP 409 fırlatır.
    """
    return prescription_service.update_draft_prescription(
        db=db,
        doctor=mevcut_doktor,
        prescription_id=prescription_id,
        input_data=input_data,
        actor_user=mevcut_kullanici,
    )


@router.patch("/prescriptions/{prescription_id}/issue", response_model=PrescriptionResponse)
def recete_onayla_ve_resmilestir(
    prescription_id: int,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_doktor: Doctor = Depends(mevcut_doktor_getir),
    mevcut_kullanici: User = Depends(mevcut_kullaniciyi_getir),
):
    """
    Reçeteyi resmileştirir (ISSUED). Değiştirilemez klinik snapshot haline getirir.
    """
    return prescription_service.issue_prescription(
        db=db,
        doctor=mevcut_doktor,
        prescription_id=prescription_id,
        actor_user=mevcut_kullanici,
    )


@router.patch("/prescriptions/{prescription_id}/cancel", response_model=PrescriptionResponse)
def recete_iptal_et(
    prescription_id: int,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_doktor: Doctor = Depends(mevcut_doktor_getir),
    mevcut_kullanici: User = Depends(mevcut_kullaniciyi_getir),
):
    """
    Reçeteyi iptal eder (CANCELLED).
    """
    return prescription_service.cancel_prescription(
        db=db,
        doctor=mevcut_doktor,
        prescription_id=prescription_id,
        actor_user=mevcut_kullanici,
    )

from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import veritabani_oturumu_al
from app.api.deps import mevcut_kullaniciyi_getir
from app.models.user import User, UserRole
from app.models.patient import Patient
from app.schemas.prescription import PrescriptionResponse
from app.services import prescription_service

router = APIRouter()


@router.get("/prescriptions", response_model=List[PrescriptionResponse])
def hasta_kendi_recetelerini_listeler(
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_kullanici: User = Depends(mevcut_kullaniciyi_getir),
):
    """
    Hasta kullanıcısının kendi onaylanmış (ISSUED) reçetelerini getirir.
    """
    if mevcut_kullanici.role != UserRole.PATIENT:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Bu uç noktaya sadece hasta rolündeki kullanıcılar erişebilir.")

    patient = db.query(Patient).filter(
        Patient.user_id == mevcut_kullanici.id,
        Patient.clinic_id == mevcut_kullanici.clinic_id,
    ).first()

    if not patient:
        return []

    return prescription_service.get_patient_prescriptions(
        db=db,
        clinic_id=mevcut_kullanici.clinic_id,
        patient_id=patient.id,
        is_patient_user=True,
    )

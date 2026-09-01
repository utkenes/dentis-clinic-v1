from typing import List, Any
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import veritabani_oturumu_al
from app.api.deps import mevcut_admin_getir
from app.models.user import User
from app.schemas.patient import PatientMergeRequest, PatientDuplicateMatch, PatientResponse
from app.services import patient_merge_service

router = APIRouter()


@router.get("/duplicates", response_model=List[PatientDuplicateMatch])
def duplikasyonlari_tara(
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_admin: User = Depends(mevcut_admin_getir),
) -> Any:
    """
    Klinik içerisindeki potansiyel duplike hasta kayıtlarını listeler.
    Aynı telefon, e-posta, TCKN veya ad+soyad+doğum tarihi kriterlerine göre tarar.
    Sadece ADMIN yetkisine açıktır.
    """
    matches = patient_merge_service.find_duplicate_patients(db, mevcut_admin.clinic_id)
    return matches


@router.post("/merge", response_model=PatientResponse)
def hastalari_birlestir(
    merge_req: PatientMergeRequest,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_admin: User = Depends(mevcut_admin_getir),
) -> Any:
    """
    İkincil hasta kaydını birincil hasta kaydı altında tüm alt ilişkileriyle birleştirir.
    İkincil hasta arşivlenir. Sadece ADMIN yetkisine açıktır.
    """
    return patient_merge_service.merge_patients(
        db=db,
        clinic_id=mevcut_admin.clinic_id,
        primary_patient_id=merge_req.primary_patient_id,
        secondary_patient_id=merge_req.secondary_patient_id,
        current_user=mevcut_admin,
    )

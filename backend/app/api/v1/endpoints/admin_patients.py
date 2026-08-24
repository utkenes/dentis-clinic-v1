"""
Yönetim (Admin & Staff) Hasta Uç Noktası.

Bu modül /admin/patients uç noktasını yönetir.
"""

from typing import List, Any
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import veritabani_oturumu_al
from app.api.deps import mevcut_personel_getir
from app.models.user import User
from app.models.patient import Patient
from app.schemas.patient import PatientResponse
from app.schemas.patient_preference import PatientPreferenceResponse, PatientPreferenceUpdate
from app.services import clinic_service, patient_preference_service

router = APIRouter()


@router.get("", response_model=List[PatientResponse])
def klinik_hastalarini_listele(
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_personel: User = Depends(mevcut_personel_getir),
) -> Any:
    """
    Oturum açmış personelin/adminin kliniğine ait hastaları listeler.
    Multi-tenant izolasyonu: Klinik ID token/oturum kullanıcısından türetilir.
    """
    return clinic_service.klinik_hastalarini_getir(db=db, klinik_id=mevcut_personel.clinic_id)


@router.get("/{patient_id}/preferences", response_model=PatientPreferenceResponse)
def hasta_tercihlerini_getir_admin(
    patient_id: int,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_personel: User = Depends(mevcut_personel_getir),
) -> Any:
    """
    Klinik personeli/admin tarafından hastanın iletişim tercihlerini getirir.
    Multi-tenant izolasyonu: Yalnızca kendi kliniğindeki hastaların tercihlerine erişebilir.
    """
    hasta = db.query(Patient).filter(Patient.id == patient_id, Patient.clinic_id == mevcut_personel.clinic_id).first()
    if not hasta:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Hasta bulunamadı veya yetkisiz erişim.",
        )
    return patient_preference_service.get_patient_preference(db=db, patient=hasta)


@router.patch("/{patient_id}/preferences", response_model=PatientPreferenceResponse)
def hasta_tercihlerini_guncelle_admin(
    patient_id: int,
    tercih_guncelleme: PatientPreferenceUpdate,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_personel: User = Depends(mevcut_personel_getir),
) -> Any:
    """
    Klinik personeli/admin tarafından hastanın iletişim tercihlerini günceller ve denetim izi (audit) kaydeder.
    """
    hasta = db.query(Patient).filter(Patient.id == patient_id, Patient.clinic_id == mevcut_personel.clinic_id).first()
    if not hasta:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Hasta bulunamadı veya yetkisiz erişim.",
        )
    return patient_preference_service.update_patient_preference(
        db=db,
        patient=hasta,
        update_data=tercih_guncelleme,
        actor_user=mevcut_personel,
    )


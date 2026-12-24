"""
Yönetim (Admin & Staff & Doctor) Hasta Uç Noktası.

Bu modül /admin/patients uç noktasını yönetir.
"""

from typing import List, Optional, Any
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session

from app.db.session import veritabani_oturumu_al
from app.api.deps import mevcut_personel_getir, get_user_clinic_id
from app.models.user import User
from app.models.patient import Patient
from app.schemas.patient import PatientResponse, PatientSearchResponse
from app.schemas.patient_preference import PatientPreferenceResponse, PatientPreferenceUpdate
from app.services import clinic_service, patient_preference_service

router = APIRouter()


@router.get("", response_model=List[PatientSearchResponse])
def klinik_hastalarini_listele(
    search: Optional[str] = Query(None, description="Ad, soyad, telefon veya e-posta ile arama"),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_personel: User = Depends(mevcut_personel_getir),
) -> Any:
    """
    Oturum açmış personelin/adminin/doktorun kliniğine ait hastaları arama ve sayfalama ile listeler.
    Multi-tenant izolasyonu: Klinik ID token/oturum kullanıcısından türetilir.
    """
    clinic_id = get_user_clinic_id(mevcut_personel, db)
    return clinic_service.klinik_hastalarini_getir(
        db=db,
        klinik_id=clinic_id,
        search=search,
        skip=skip,
        limit=limit,
    )


@router.get("/{patient_id}/preferences", response_model=PatientPreferenceResponse)
def hasta_tercihlerini_getir_admin(
    patient_id: int,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_personel: User = Depends(mevcut_personel_getir),
) -> Any:
    """
    Klinik personeli/admin/doktor tarafından hastanın iletişim tercihlerini getirir.
    Multi-tenant izolasyonu: Yalnızca kendi kliniğindeki hastaların tercihlerine erişebilir.
    """
    clinic_id = get_user_clinic_id(mevcut_personel, db)
    hasta = db.query(Patient).filter(Patient.id == patient_id, Patient.clinic_id == clinic_id).first()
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
    Klinik personeli/admin/doktor tarafından hastanın iletişim tercihlerini günceller ve denetim izi (audit) kaydeder.
    """
    clinic_id = get_user_clinic_id(mevcut_personel, db)
    hasta = db.query(Patient).filter(Patient.id == patient_id, Patient.clinic_id == clinic_id).first()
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

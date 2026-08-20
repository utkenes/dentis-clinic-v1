"""
Yönetim (Admin & Staff) Hasta Uç Noktası.

Bu modül /admin/patients uç noktasını yönetir.
"""

from typing import List, Any
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import veritabani_oturumu_al
from app.api.deps import mevcut_personel_getir
from app.models.user import User
from app.schemas.patient import PatientResponse
from app.services import clinic_service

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

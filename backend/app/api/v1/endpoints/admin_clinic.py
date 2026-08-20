"""
Yönetim (Admin & Staff) Klinik Profili Uç Noktaları.

Bu modül /admin/clinic uç noktasını yönetir.
"""

from typing import Any
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import veritabani_oturumu_al
from app.api.deps import mevcut_personel_getir, mevcut_admin_getir
from app.models.user import User
from app.schemas.clinic import ClinicResponse, ClinicUpdate
from app.services import clinic_service

router = APIRouter()


@router.get("", response_model=ClinicResponse)
def klinik_bilgisi_getir(
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_personel: User = Depends(mevcut_personel_getir),
) -> Any:
    """
    Oturum açmış personelin veya adminin klinik profil detayını getirir.
    """
    return clinic_service.klinik_getir(db=db, klinik_id=mevcut_personel.clinic_id)


@router.patch("", response_model=ClinicResponse)
def klinik_bilgisi_guncelle(
    guncelleme_veri: ClinicUpdate,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_admin: User = Depends(mevcut_admin_getir),
) -> Any:
    """
    Klinik profil detayını günceller (Sadece Admin).
    """
    return clinic_service.klinik_guncelle(
        db=db, klinik_id=mevcut_admin.clinic_id, guncelleme_veri=guncelleme_veri, actor_user=mevcut_admin
    )

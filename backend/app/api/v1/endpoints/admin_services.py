"""
Yönetim (Admin & Staff) Hizmet (Servis) Uç Noktaları.

Bu modül /admin/services uç noktalarını yönetir.
"""

from typing import List, Any
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.db.session import veritabani_oturumu_al
from app.api.deps import mevcut_personel_getir, mevcut_admin_getir, get_user_clinic_id

from app.models.user import User
from app.schemas.service import HizmetOlusturIstegi, HizmetGuncelleIstegi, HizmetCevabi
from app.services import clinic_service

router = APIRouter()


@router.get("", response_model=List[HizmetCevabi])
def hizmetleri_listele(
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_personel: User = Depends(mevcut_personel_getir),
) -> Any:
    """
    Kliniğe ait tüm hizmetleri listeler (Personel veya Admin erişebilir).
    """
    return clinic_service.hizmetleri_getir(db, klinik_id=get_user_clinic_id(mevcut_personel, db))


@router.get("/{service_id}", response_model=HizmetCevabi)
def hizmet_detay_getir(
    service_id: int,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_personel: User = Depends(mevcut_personel_getir),
) -> Any:
    """
    Hizmet detayını getirir.
    """
    return clinic_service.hizmet_getir(db, klinik_id=get_user_clinic_id(mevcut_personel, db), hizmet_id=service_id)


@router.post("", response_model=HizmetCevabi, status_code=status.HTTP_201_CREATED)
def yeni_hizmet_olustur(
    hizmet_veri: HizmetOlusturIstegi,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_admin: User = Depends(mevcut_admin_getir),
) -> Any:
    """
    Yeni bir hizmet ekler (Sadece Admin).
    """
    return clinic_service.hizmet_olustur(db, klinik_id=mevcut_admin.clinic_id, hizmet_veri=hizmet_veri)


@router.patch("/{service_id}", response_model=HizmetCevabi)
def hizmet_bilgisi_guncelle(
    service_id: int,
    guncelleme_veri: HizmetGuncelleIstegi,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_admin: User = Depends(mevcut_admin_getir),
) -> Any:
    """
    Hizmeti günceller (Sadece Admin).
    """
    return clinic_service.hizmet_guncelle(
        db, klinik_id=mevcut_admin.clinic_id, hizmet_id=service_id, guncelleme_veri=guncelleme_veri
    )


@router.delete("/{service_id}", response_model=HizmetCevabi)
def hizmeti_pasife_al(
    service_id: int,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_admin: User = Depends(mevcut_admin_getir),
) -> Any:
    """
    Hizmeti pasife alır (Soft delete, Sadece Admin).
    """
    return clinic_service.hizmet_pasife_al(db, klinik_id=mevcut_admin.clinic_id, hizmet_id=service_id)

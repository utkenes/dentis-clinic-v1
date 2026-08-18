"""
Herkese Açık (Public) Klinik, Doktor ve Hizmet Uç Noktaları.

Bu modül /clinics/{clinic_id}/doctors ve /clinics/{clinic_id}/services uç noktalarını sunar.
Sadece aktif durumdaki doktorlar ve hizmetler kamuya açık olarak döndürülür.
"""

from typing import List, Any
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import veritabani_oturumu_al
from app.schemas.doctor import DoktorCevabi
from app.schemas.service import HizmetCevabi
from app.services import clinic_service

router = APIRouter()


@router.get("/{clinic_id}/doctors", response_model=List[DoktorCevabi])
def kamuya_acik_doktorlari_listele(
    clinic_id: int,
    db: Session = Depends(veritabani_oturumu_al),
) -> Any:
    """
    Kliniğe ait sadece aktif doktorları kamuya açık olarak listeler.
    """
    return clinic_service.doktorlari_getir(db, klinik_id=clinic_id, sadece_aktif=True)


@router.get("/{clinic_id}/doctors/{doctor_id}", response_model=DoktorCevabi)
def kamuya_acik_doktor_detay_getir(
    clinic_id: int,
    doctor_id: int,
    db: Session = Depends(veritabani_oturumu_al),
) -> Any:
    """
    Sadece aktif durumdaki tek bir doktorun detaylarını kamuya açık olarak getirir.
    """
    return clinic_service.doktor_getir(db, klinik_id=clinic_id, doktor_id=doctor_id, sadece_aktif=True)


@router.get("/{clinic_id}/services", response_model=List[HizmetCevabi])
def kamuya_acik_hizmetleri_listele(
    clinic_id: int,
    db: Session = Depends(veritabani_oturumu_al),
) -> Any:
    """
    Kliniğe ait sadece aktif hizmetleri kamuya açık olarak listeler.
    """
    return clinic_service.hizmetleri_getir(db, klinik_id=clinic_id, sadece_aktif=True)

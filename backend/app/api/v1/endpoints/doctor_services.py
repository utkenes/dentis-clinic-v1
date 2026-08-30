"""
Doktor Portal - Hizmetler Uç Noktası.
"""

from typing import List, Any
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import veritabani_oturumu_al
from app.api.deps import mevcut_doktor_getir
from app.models.doctor import Doctor
from app.models.service import Service
from app.schemas.service import HizmetCevabi

router = APIRouter()


@router.get("/services", response_model=List[HizmetCevabi])
def doktor_hizmetlerini_listele(
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_doktor: Doctor = Depends(mevcut_doktor_getir),
) -> Any:
    """
    Kimliği doğrulanmış doktorun kliniğine ait ve aktif olan hizmetleri listeler.
    Doktor hızlı randevu oluşturma modalı bu uç noktayı kullanır.
    """
    if mevcut_doktor.services:
        # Doktor ile özel eşleştirilmiş aktif hizmetler varsa
        active_services = [s for s in mevcut_doktor.services if s.is_active and s.clinic_id == mevcut_doktor.clinic_id]
        if active_services:
            return active_services

    # Klinik genelindeki tüm aktif hizmetler
    return (
        db.query(Service)
        .filter(Service.clinic_id == mevcut_doktor.clinic_id, Service.is_active == True)
        .order_by(Service.name)
        .all()
    )

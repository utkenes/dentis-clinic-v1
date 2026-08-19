"""
Kamuya Açık Randevu Uygunluk (Availability) Uç Noktası.
"""

from datetime import date
from typing import Any
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db.session import veritabani_oturumu_al
from app.schemas.availability import MusaittikYaniti
from app.services import availability_service

router = APIRouter()


@router.get("/{clinic_id}/availability", response_model=MusaittikYaniti)
def randevu_musaitlik_saatlerini_getir(
    clinic_id: int,
    doctor_id: int = Query(..., description="Seçilen doktor ID'si"),
    service_id: int = Query(..., description="Seçilen hizmet ID'si"),
    target_date: date = Query(..., alias="date", description="Randevu tarihi (YYYY-AA-GG)"),
    db: Session = Depends(veritabani_oturumu_al),
) -> Any:
    """
    Klinik, doktor, hizmet ve tarih için alınabilir randevu saat dilimlerini hesaplar ve döndürür.
    """
    return availability_service.uygun_randevu_saatlerini_getir(
        db=db,
        klinik_id=clinic_id,
        doktor_id=doctor_id,
        hizmet_id=service_id,
        hedef_tarih=target_date,
    )

from typing import Any, List, Optional
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import veritabani_oturumu_al
from app.api.deps import mevcut_kullaniciyi_getir
from app.models.user import User
from app.schemas.phase13 import PatientIntakePayload, PatientIntakeResponse
from app.services import intake_service

router = APIRouter()


@router.get("/appointments/{appointment_id}/intake", response_model=PatientIntakeResponse)
def hasta_randevu_anamnez_getir(
    appointment_id: int,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_kullanici: User = Depends(mevcut_kullaniciyi_getir),
) -> Any:
    """
    Hastanın randevusu için mevcut anamnez / ön bilgi formunu getirir.
    """
    return intake_service.get_or_create_appointment_intake(db, mevcut_kullanici, appointment_id)


@router.put("/appointments/{appointment_id}/intake", response_model=PatientIntakeResponse)
def hasta_randevu_anamnez_guncelle_veya_gonder(
    appointment_id: int,
    payload: PatientIntakePayload,
    is_submit: Optional[bool] = False,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_kullanici: User = Depends(mevcut_kullaniciyi_getir),
) -> Any:
    """
    Anamnez formunu taslak olarak kaydeder (is_submit=False) veya kesin olarak gönderir (is_submit=True).
    """
    if is_submit:
        return intake_service.submit_intake(db, mevcut_kullanici, appointment_id, payload)
    return intake_service.save_draft_intake(db, mevcut_kullanici, appointment_id, payload)

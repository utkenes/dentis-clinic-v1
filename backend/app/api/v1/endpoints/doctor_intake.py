from typing import Any
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import veritabani_oturumu_al
from app.api.deps import mevcut_doktor_getir, mevcut_kullaniciyi_getir
from app.models.doctor import Doctor
from app.models.user import User
from app.schemas.phase13 import PatientIntakeResponse, IntakeWarningsResponse
from app.services import intake_service

router = APIRouter()


@router.get("/appointments/{appointment_id}/intake")
def doktor_randevu_anamnez_incele(
    appointment_id: int,
    db: Session = Depends(veritabani_oturumu_al),
    doktor: Doctor = Depends(mevcut_doktor_getir),
) -> Any:
    """
    Doktorun kendisine atanmış randevunun hasta anamnez formunu ve tıbbi uyarı risklerini çekmesini sağlar.
    """
    intake, warnings = intake_service.get_doctor_appointment_intake(
        db=db, doctor=doktor, appointment_id=appointment_id
    )

    return {
        "intake": PatientIntakeResponse.model_validate(intake),
        "warnings": warnings,
    }


@router.patch("/appointments/{appointment_id}/intake/review", response_model=PatientIntakeResponse)
def doktor_anamnez_incelendi_isaretle(
    appointment_id: int,
    db: Session = Depends(veritabani_oturumu_al),
    doktor: Doctor = Depends(mevcut_doktor_getir),
    mevcut_kullanici: User = Depends(mevcut_kullaniciyi_getir),
) -> Any:
    """
    Doktor hasta anamnez formunu incelediğini onaylar (status=REVIEWED).
    """
    return intake_service.review_intake(
        db=db, doctor=doktor, appointment_id=appointment_id, actor_user=mevcut_kullanici
    )

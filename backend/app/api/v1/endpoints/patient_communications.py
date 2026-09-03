from typing import Any, List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import veritabani_oturumu_al
from app.api.deps import mevcut_kullaniciyi_getir
from app.models.user import User, UserRole
from app.models.patient import Patient
from app.models.communication import CommunicationMessage
from app.schemas.communication import CommunicationMessageResponse

router = APIRouter()


@router.get("/communications", response_model=List[CommunicationMessageResponse])
def hasta_kendi_iletisim_gecmisini_getir(
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_kullanici: User = Depends(mevcut_kullaniciyi_getir),
) -> Any:
    """
    Oturum açmış hastanın kendisine gönderilen iletişim geçmişini döndürür.
    Hasta rolü dışında doğrudan erişilemez (Hasta A, Hasta B verisine erişemez).
    """
    if mevcut_kullanici.role == UserRole.PLATFORM_ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="PLATFORM_ADMIN hasta iletişim geçmişine erişemez.")

    patient = db.query(Patient).filter(Patient.user_id == mevcut_kullanici.id, Patient.clinic_id == mevcut_kullanici.clinic_id).first()
    if not patient:
        return []

    messages = (
        db.query(CommunicationMessage)
        .filter(
            CommunicationMessage.patient_id == patient.id,
            CommunicationMessage.clinic_id == mevcut_kullanici.clinic_id,
        )
        .order_by(CommunicationMessage.created_at.desc())
        .limit(50)
        .all()
    )

    return messages

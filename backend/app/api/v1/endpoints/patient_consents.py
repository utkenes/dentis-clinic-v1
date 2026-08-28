from typing import Any, List, Optional
from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.db.session import veritabani_oturumu_al
from app.api.deps import mevcut_kullaniciyi_getir
from app.models.user import User
from app.schemas.phase13 import PatientConsentResponse, PatientConsentRespond
from app.services import consent_service

router = APIRouter()


@router.get("", response_model=List[PatientConsentResponse])
def hasta_riza_formlarini_listele(
    status: Optional[str] = None,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_kullanici: User = Depends(mevcut_kullaniciyi_getir),
) -> Any:
    """
    Hastanın onayına sunulmuş veya imzalanmış onam formlarını listeler.
    """
    return consent_service.get_patient_consents(
        db=db, request_user=mevcut_kullanici, status_filter=status
    )


@router.post("/{consent_id}/respond", response_model=PatientConsentResponse)
def hasta_riza_formunu_yanitla(
    consent_id: int,
    data: PatientConsentRespond,
    request: Request,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_kullanici: User = Depends(mevcut_kullaniciyi_getir),
) -> Any:
    """
    Hasta bir rıza formunu onaylar (ACCEPT) veya reddeder (DECLINE).
    İşlem sonrası sabit bir metin ve karar anı anlık görüntüsü (snapshot) oluşturulur.
    """
    user_agent = request.headers.get("user-agent")
    ip_address = request.client.host if request.client else None

    return consent_service.respond_to_consent(
        db=db,
        request_user=mevcut_kullanici,
        consent_id=consent_id,
        data=data,
        user_agent=user_agent,
        ip_address=ip_address,
    )

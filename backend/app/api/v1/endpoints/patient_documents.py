from typing import Any, List, Optional
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import veritabani_oturumu_al
from app.api.deps import mevcut_kullaniciyi_getir
from app.models.user import User
from app.schemas.phase13 import ClinicalDocumentResponse
from app.services import document_service

router = APIRouter()


@router.get("", response_model=List[ClinicalDocumentResponse])
def hasta_kendi_belgelerini_listele(
    document_type: Optional[str] = None,
    appointment_id: Optional[int] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_kullanici: User = Depends(mevcut_kullaniciyi_getir),
) -> Any:
    """
    Hastanın kendisine açık (patient_visible=True) sağlık ve klinik belgelerini listeler.
    """
    return document_service.get_patient_documents(
        db=db,
        request_user=mevcut_kullanici,
        document_type=document_type,
        appointment_id=appointment_id,
        date_from=date_from,
        date_to=date_to,
    )


@router.get("/{document_id}", response_model=ClinicalDocumentResponse)
def hasta_belge_detayi_getir(
    document_id: int,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_kullanici: User = Depends(mevcut_kullaniciyi_getir),
) -> Any:
    """
    Belirli bir belgenin detay ve meta verilerini getirir.
    """
    return document_service.get_document_by_id(db, mevcut_kullanici, document_id)

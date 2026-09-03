from typing import Any, List, Optional
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.db.session import veritabani_oturumu_al
from app.api.deps import mevcut_admin_getir, mevcut_personel_getir
from app.models.user import User
from app.models.communication import CommunicationMessage, CommunicationMessageStatus, CommunicationChannel
from app.schemas.communication import CommunicationMessageResponse
from app.services import communication_service, audit_service

router = APIRouter()


@router.get("", response_model=List[CommunicationMessageResponse])
def klinik_iletisim_kuyrugunu_listele(
    channel: Optional[CommunicationChannel] = Query(None, description="Kanal filtresi (EMAIL, SMS, IN_APP)"),
    status_filter: Optional[CommunicationMessageStatus] = Query(None, alias="status", description="Durum filtresi"),
    patient_id: Optional[int] = Query(None, description="Hasta ID filtresi"),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_personel: User = Depends(mevcut_personel_getir),
) -> Any:
    """
    Klinik iletişim mesaj geçmişini ve kuyruğunu listeler.
    Multi-tenant izolasyonu: Token kullanıcısının klinik_id değeri esas alınır.
    """
    query = db.query(CommunicationMessage).filter(CommunicationMessage.clinic_id == mevcut_personel.clinic_id)

    if channel:
        query = query.filter(CommunicationMessage.channel == channel.value)
    if status_filter:
        query = query.filter(CommunicationMessage.status == status_filter.value)
    if patient_id:
        query = query.filter(CommunicationMessage.patient_id == patient_id)

    return query.order_by(CommunicationMessage.created_at.desc()).offset(skip).limit(limit).all()


@router.post("/{message_id}/retry", response_model=CommunicationMessageResponse)
def manuel_iletisim_yeniden_dene(
    message_id: int,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_admin: User = Depends(mevcut_admin_getir),
) -> Any:
    """
    Başarısız olan veya kuyrukta bekleyen mesajı manuel olarak yeniden dener.
    Audit log üretilir (COMMUNICATION_MANUAL_RETRY).
    """
    msg = db.query(CommunicationMessage).filter(
        CommunicationMessage.id == message_id,
        CommunicationMessage.clinic_id == mevcut_admin.clinic_id,
    ).first()

    if not msg:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Mesaj bulunamadı.")

    msg.status = CommunicationMessageStatus.QUEUED.value
    msg.scheduled_for = datetime.now(timezone.utc)
    db.commit()

    # Process immediately
    processed_msg = communication_service.process_single_message(db=db, message_id=msg.id)

    audit_service.log_audit(
        db=db,
        clinic_id=mevcut_admin.clinic_id,
        actor_user=mevcut_admin,
        action="COMMUNICATION_MANUAL_RETRY",
        entity_type="communication_message",
        entity_id=msg.id,
        new_values={"message_id": msg.id, "status": processed_msg.status},
    )

    return processed_msg


@router.post("/{message_id}/cancel", response_model=CommunicationMessageResponse)
def manuel_iletisim_iptal_et(
    message_id: int,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_admin: User = Depends(mevcut_admin_getir),
) -> Any:
    """
    Kuyruktaki mesajı manuel olarak iptal eder.
    Audit log üretilir (COMMUNICATION_CANCELLED).
    """
    msg = db.query(CommunicationMessage).filter(
        CommunicationMessage.id == message_id,
        CommunicationMessage.clinic_id == mevcut_admin.clinic_id,
    ).first()

    if not msg:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Mesaj bulunamadı.")

    msg.status = CommunicationMessageStatus.CANCELLED.value
    msg.failure_reason = "CANCELLED_BY_ADMIN"
    db.commit()

    audit_service.log_audit(
        db=db,
        clinic_id=mevcut_admin.clinic_id,
        actor_user=mevcut_admin,
        action="COMMUNICATION_CANCELLED",
        entity_type="communication_message",
        entity_id=msg.id,
        new_values={"message_id": msg.id},
    )

    return msg

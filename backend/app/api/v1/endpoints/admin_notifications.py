"""
Yönetim (Admin & Staff) Bildirim Operasyonları API Uç Noktaları.
"""

from datetime import datetime
from typing import List, Optional, Any
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.db.session import veritabani_oturumu_al
from app.api.deps import mevcut_personel_getir, mevcut_admin_getir
from app.models.user import User
from app.models.notification import Notification, NotificationChannel, NotificationStatus
from app.models.patient import Patient
from app.schemas.notification import NotificationResponse, mask_recipient_value
from app.services import notification_service
from app.core.rate_limiter import check_rate_limit

router = APIRouter()


@router.get("", response_model=List[NotificationResponse])
def klinik_bildirim_gecmisini_listele(
    patient_id: Optional[int] = Query(None, description="Hasta ID filtresi"),
    appointment_id: Optional[int] = Query(None, description="Randevu ID filtresi"),
    channel: Optional[NotificationChannel] = Query(None, description="Kanal filtresi (IN_APP, EMAIL, SMS)"),
    status_filter: Optional[NotificationStatus] = Query(None, alias="status", description="Gönderim durum filtresi"),
    start_date: Optional[str] = Query(None, description="Başlangıç tarihi (YYYY-MM-DD)"),
    end_date: Optional[str] = Query(None, description="Bitiş tarihi (YYYY-MM-DD)"),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_personel: User = Depends(mevcut_personel_getir),
) -> Any:
    """
    Kliniğe ait bildirim teslimat geçmişini filtrelerle listeler.
    Multi-tenant izolasyonu: Yalnızca kullanıcının kendi klinik ID'sine ait veriler erişilebilir.
    Alıcı verisi maskelenmiş olarak dönülür (j***e@example.com).
    """
    query = db.query(Notification).filter(Notification.clinic_id == mevcut_personel.clinic_id)

    if patient_id:
        hasta = db.query(Patient).filter(Patient.id == patient_id, Patient.clinic_id == mevcut_personel.clinic_id).first()
        if hasta:
            query = query.filter(Notification.user_id == hasta.user_id)

    if appointment_id:
        query = query.filter(Notification.appointment_id == appointment_id)

    if channel:
        query = query.filter(Notification.channel == channel.value)

    if status_filter:
        query = query.filter(Notification.status == status_filter.value)

    if start_date:
        try:
            s_dt = datetime.strptime(start_date, "%Y-%m-%d")
            query = query.filter(Notification.created_at >= s_dt)
        except ValueError:
            pass

    if end_date:
        try:
            e_dt = datetime.strptime(end_date, "%Y-%m-%d")
            query = query.filter(Notification.created_at <= e_dt)
        except ValueError:
            pass

    bildirimler = query.order_by(Notification.created_at.desc()).offset(skip).limit(limit).all()

    result = []
    for b in bildirimler:
        resp = NotificationResponse.model_validate(b)
        resp.masked_recipient = mask_recipient_value(b.recipient)
        result.append(resp)
    return result


@router.post(
    "/{notification_id}/retry",
    response_model=NotificationResponse,
    dependencies=[Depends(check_rate_limit("admin_retry", limit_per_minute=10))],
)
def bildirimi_yeniden_dene(
    notification_id: int,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_admin: User = Depends(mevcut_admin_getir),
) -> Any:
    """
    Başarısız bildirim için manuel yeniden deneme (Retry) başlatır.
    
    YETKİLENDİRME & DURUM MAKİNESİ KURALLARI:
    - Sadece ADMIN rolündeki kullanıcılar tarafından çalıştırılabilir (HTTP 403).
    - SENT durumundaki bildirimler yeniden denenemez (HTTP 400 Bad Request).
    - Atomik Denetim İzi (Audit Log) aynı veritabanı transaction'ında yazılır.
    """
    guncellenmis = notification_service.retry_notification(
        db=db,
        notification_id=notification_id,
        actor_user=mevcut_admin,
    )
    resp = NotificationResponse.model_validate(guncellenmis)
    resp.masked_recipient = mask_recipient_value(guncellenmis.recipient)
    return resp

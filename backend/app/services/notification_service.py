"""
Bildirim Servisi, Sağlayıcı Kaydı (Provider Registry) ve İdempotent Bildirim Dağıtımı.

Bu modül randevu bildirimlerini (oluşturuldu, onaylandı, iptal edildi, hatırlatma, tamamlandı)
hasta iletişim tercihlerine ve sağlayıcı kaydına (Provider Registry) göre yönetir.

KURALLAR:
1. İdempotency: UNIQUE(clinic_id, event_key, channel)
2. Veritabanı ve Dış Servis Ayrımı: Dış e-posta/SMS çağrıları DB transaction haricinde veya commit sonrası çalışır.
3. Sunucu Tarafı Durum Makinesi (State Machine):
   PENDING -> SENT | FAILED
   FAILED -> RETRYING
   RETRYING -> SENT | FAILED
   SENT durumundaki bildirimler YENİDEN DENENEMEZ (HTTP 400).
4. İzin ve Denetim: Manuel retry işlemleri ADMIN yetkisi gerektirir ve aynı DB transaction'ında denetlenir (audit).
"""

from datetime import datetime, timezone
from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from fastapi import HTTPException, status

from app.models.notification import Notification, NotificationChannel, NotificationStatus
from app.models.patient import Patient
from app.models.user import User, UserRole
from app.models.appointment import Appointment
from app.services.notification_provider import provider_registry, ProviderRegistry
from app.services.patient_preference_service import get_patient_preference
from app.services import audit_service


MAX_RETRIES = 3


def bildirim_olustur(
    db: Session,
    clinic_id: int,
    user_id: int,
    title: str,
    body: str,
    appointment_id: Optional[int] = None,
    event_key: Optional[str] = None,
    channel: str = NotificationChannel.IN_APP.value,
    recipient: Optional[str] = None,
) -> Optional[Notification]:
    """
    Geriye dönük uyumluluk ve tekil kanal bildirimi oluşturma yardımcısı.
    İdempotency: UNIQUE(clinic_id, event_key, channel) denetimi yapılır.
    DİKKAT: Alt seviye bildirim yardımcısı asla ana db.rollback() çağırarak çağıranın
    ana veritabanı işlemini (transaction) bozmamalıdır. Savepoint (begin_nested) kullanılır.
    """
    if event_key:
        mevcut = (
            db.query(Notification)
            .filter(
                Notification.clinic_id == clinic_id,
                Notification.event_key == event_key,
                Notification.channel == channel,
            )
            .first()
        )
        if mevcut:
            return mevcut

    is_in_app = channel == NotificationChannel.IN_APP.value
    yeni_durum = NotificationStatus.SENT.value if is_in_app else NotificationStatus.PENDING.value
    simdi = datetime.now(timezone.utc)

    bildirim = Notification(
        clinic_id=clinic_id,
        user_id=user_id,
        appointment_id=appointment_id,
        title=title,
        body=body,
        event_key=event_key,
        channel=channel,
        status=yeni_durum,
        recipient=recipient,
        attempt_count=1 if is_in_app else 0,
        sent_at=simdi if is_in_app else None,
        last_attempt_at=simdi if is_in_app else None,
        provider_message_id=f"in_app_{event_key or 'direct'}" if is_in_app else None,
        is_read=False,
    )
    
    try:
        with db.begin_nested():
            db.add(bildirim)
            db.flush()
    except IntegrityError:
        return (
            db.query(Notification)
            .filter(
                Notification.clinic_id == clinic_id,
                Notification.event_key == event_key,
                Notification.channel == channel,
            )
            .first()
        )
    return bildirim


def dispatch_appointment_event(
    db: Session,
    appointment: Appointment,
    event_type: str,  # e.g. "created", "confirmed", "cancelled", "completed", "reminder"
    title: str,
    body: str,
    custom_event_key: Optional[str] = None,
    registry: Optional[ProviderRegistry] = None,
) -> List[Notification]:
    """
    Domain etkinliği tetiklendiğinde hastanın iletişim tercihlerini denetler
    ve aktif kanallar için Notification kayıtlarını PENDING/SENT olarak DB transaction'ında oluşturur.
    
    Dış e-posta/SMS gönderimleri DB commit sonrası deliver_pending_notifications ile yürütülür.
    """
    hasta = db.query(Patient).filter(Patient.id == appointment.patient_id).first()
    if not hasta:
        return []

    user_id = hasta.user_id
    clinic_id = appointment.clinic_id
    event_key = custom_event_key or f"appointment:{appointment.id}:{event_type}"

    pref = get_patient_preference(db, hasta)

    # Hatırlatma kontrolleri
    if event_type == "reminder" and not pref.appointment_reminders_enabled:
        return []

    hedef_kanallar = []
    if pref.in_app_enabled:
        hedef_kanallar.append((NotificationChannel.IN_APP.value, None))
    if pref.email_enabled and hasta.email:
        hedef_kanallar.append((NotificationChannel.EMAIL.value, hasta.email))
    if pref.sms_enabled and hasta.phone:
        hedef_kanallar.append((NotificationChannel.SMS.value, hasta.phone))

    olusturulanlar = []
    for kanal, alici in hedef_kanallar:
        mevcut = (
            db.query(Notification)
            .filter(
                Notification.clinic_id == clinic_id,
                Notification.event_key == event_key,
                Notification.channel == kanal,
            )
            .first()
        )
        if mevcut:
            continue

        b = bildirim_olustur(
            db=db,
            clinic_id=clinic_id,
            user_id=user_id,
            title=title,
            body=body,
            appointment_id=appointment.id,
            event_key=event_key,
            channel=kanal,
            recipient=alici,
        )
        if b:
            olusturulanlar.append(b)

    return olusturulanlar


def deliver_pending_notifications(
    db: Session,
    notifications: List[Notification],
    registry: Optional[ProviderRegistry] = None,
) -> None:
    """
    DB Transaction COMMIT SONRASI çağrılır.
    PENDING durumundaki e-posta/SMS bildirimlerini ProviderRegistry üzerinden dış servislere iletir.
    """
    reg = registry or provider_registry
    guncellendi = False

    for notif in notifications:
        if notif.status != NotificationStatus.PENDING.value:
            continue

        provider = reg.get(notif.channel)
        simdi = datetime.now(timezone.utc)
        notif.attempt_count += 1
        notif.last_attempt_at = simdi

        res = provider.send(notif)
        if res.success:
            notif.status = NotificationStatus.SENT.value
            notif.sent_at = simdi
            notif.provider_message_id = res.provider_message_id
            notif.failure_reason = None
            guncellendi = True
        else:
            notif.status = NotificationStatus.FAILED.value
            notif.failed_at = simdi
            notif.failure_reason = res.failure_reason or "Provider delivery failed"
            guncellendi = True

    if guncellendi:
        try:
            db.commit()
        except Exception:
            db.rollback()


def retry_notification(
    db: Session,
    notification_id: int,
    actor_user: User,
    registry: Optional[ProviderRegistry] = None,
) -> Notification:
    """
    Manuel Bildirim Yeniden Deneme (Admin Retry).
    
    DURUM MAKİNESİ KURALLARI:
    - Sadece FAILED veya RETRYING durumundaki bildirimler yeniden denenebilir.
    - SENT durumundaki bildirimlerin yeniden denenmesi kesinlikle ENGELLENİR (HTTP 400 Bad Request).
    - Manuel retry sadece ADMIN rolüne sahip kullanıcılar tarafından çağrılabilir (HTTP 403 Forbidden).
    - Multi-tenant izolasyonu: Bildirimin clinic_id değeri ile admin kullanıcısının clinic_id eşleşmelidir.
    - Audit kaydı aynı DB transaction'ında atılır.
    """
    if actor_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Bildirim yeniden deneme yetkisi sadece ADMIN kullanıcılarına aittir.",
        )

    notif = db.query(Notification).filter(Notification.id == notification_id).first()
    if not notif:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Bildirim kaydı bulunamadı.",
        )

    if actor_user.clinic_id is not None and notif.clinic_id != actor_user.clinic_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Farklı bir kliniğe ait bildirimi yeniden deneyemezsiniz.",
        )

    if notif.status == NotificationStatus.SENT.value:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Başarıyla gönderilmiş (SENT) bildirimler yeniden denenemez.",
        )

    eski_durum = notif.status
    notif.status = NotificationStatus.RETRYING.value
    notif.attempt_count += 1
    simdi = datetime.now(timezone.utc)
    notif.last_attempt_at = simdi

    # Atomik Audit Kaydı
    audit_service.log_audit(
        db=db,
        clinic_id=notif.clinic_id,
        actor_user=actor_user,
        action="NOTIFICATION_RETRY",
        entity_type="notification",
        entity_id=notif.id,
        old_values={"status": eski_durum, "attempt_count": notif.attempt_count - 1},
        new_values={"status": "RETRYING", "attempt_count": notif.attempt_count},
    )

    reg = registry or provider_registry
    provider = reg.get(notif.channel)
    res = provider.send(notif)

    if res.success:
        notif.status = NotificationStatus.SENT.value
        notif.sent_at = simdi
        notif.provider_message_id = res.provider_message_id
        notif.failure_reason = None
    else:
        notif.status = NotificationStatus.FAILED.value
        notif.failed_at = simdi
        notif.failure_reason = res.failure_reason or "Retry attempt failed"

    db.commit()
    db.refresh(notif)
    return notif

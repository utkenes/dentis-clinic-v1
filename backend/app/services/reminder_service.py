"""
Randevu Hatırlatma (Reminder) İş Mantığı ve İdempotent Görev Servisi.

Bu modül yaklaşan onaylı randevular için idempotent hatırlatma bildirimleri üretir.
event_key="APPOINTMENT_REMINDER_24H" seviyesinde eşsizlik kontrolü yapılarak mükerrer bildirim engellenir.
"""

from datetime import datetime, timedelta, timezone
from sqlalchemy.orm import Session
from app.models.appointment import Appointment, AppointmentStatus
from app.models.notification import Notification
from app.models.patient import Patient
from app.services import notification_service


def gonderilmesi_gereken_hatirlatmalari_islem(
    db: Session, window_hours: int = 24
) -> int:
    """
    Önümüzdeki `window_hours` (varsayılan 24 saat) içerisinde başlayacak olan CONFIRMED durumundaki randevuları sorgular.
    Her bir randevu için `event_key="APPOINTMENT_REMINDER_24H"` bildirim kaydı yoksa yeni bildirim oluşturur.
    İdempotent çalışma garantisi sunar.
    """
    simdiki_zaman = datetime.now(timezone.utc)
    hedef_zaman = simdiki_zaman + timedelta(hours=window_hours)

    event_key = f"APPOINTMENT_REMINDER_{window_hours}H"

    # Önümüzdeki window_hours içinde olan CONFIRMED randevular
    randevular = (
        db.query(Appointment)
        .filter(
            Appointment.status == AppointmentStatus.CONFIRMED,
            Appointment.start_datetime >= simdiki_zaman,
            Appointment.start_datetime <= hedef_zaman,
        )
        .all()
    )

    gonderilen_sayi = 0
    tüm_olusturulan_bildirimler = []
    for randevu in randevular:
        hasta = db.query(Patient).filter(Patient.id == randevu.patient_id).first()
        if not hasta:
            continue

        tarih_str = randevu.start_datetime.strftime("%d.%m.%Y %H:%M")
        title = "Randevu Hatırlatması"
        body = f"Sayın {hasta.first_name} {hasta.last_name}, {tarih_str} tarihindeki diş randevunuzu hatırlatırız."

        yeni_bildirimler = notification_service.dispatch_appointment_event(
            db=db,
            appointment=randevu,
            event_type="reminder",
            title=title,
            body=body,
            custom_event_key=event_key,
        )
        if yeni_bildirimler:
            gonderilen_sayi += len(yeni_bildirimler)
            tüm_olusturulan_bildirimler.extend(yeni_bildirimler)

    if gonderilen_sayi > 0:
        db.commit()
        notification_service.deliver_pending_notifications(db=db, notifications=tüm_olusturulan_bildirimler)

    return gonderilen_sayi


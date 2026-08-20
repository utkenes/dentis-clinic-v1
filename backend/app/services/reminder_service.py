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
    for randevu in randevular:
        # İdempotency kontrolü: Bu randevu için bu event_key ile bildirim gönderilmiş mi?
        mevcut_bildirim = (
            db.query(Notification)
            .filter(
                Notification.appointment_id == randevu.id,
                Notification.event_key == event_key,
            )
            .first()
        )
        if mevcut_bildirim:
            continue

        # Hastanın user_id bilgisini al
        hasta = db.query(Patient).filter(Patient.id == randevu.patient_id).first()
        if not hasta:
            continue

        tarih_str = randevu.start_datetime.strftime("%d.%m.%Y %H:%M")
        title = "Randevu Hatırlatması"
        body = f"Sayın {hasta.first_name} {hasta.last_name}, {tarih_str} tarihindeki diş randevunuzu hatırlatırız."

        notification_service.bildirim_olustur(
            db=db,
            clinic_id=randevu.clinic_id,
            user_id=hasta.user_id,
            title=title,
            body=body,
            appointment_id=randevu.id,
            event_key=event_key,
        )
        gonderilen_sayi += 1

    if gonderilen_sayi > 0:
        db.commit()

    return gonderilen_sayi

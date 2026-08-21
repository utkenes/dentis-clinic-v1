"""
Bildirim Servisi ve İdempotent Randevu Hatırlatma (Reminder) Testleri.

Bu modül event_key tabanlı hatırlatma mükerrerlik engelini ve bildirim soyutlamasını test eder.
"""

from datetime import datetime, timedelta, timezone
from app.models.appointment import Appointment, AppointmentStatus
from app.models.notification import Notification
from app.models.doctor import Doctor
from app.models.service import Service
from app.services.reminder_service import gonderilmesi_gereken_hatirlatmalari_islem


def test_idempotent_hatirlatma_mukkerrer_bildirim_olusturmaz(test_db, ornek_kullanicilar):
    """
    Yaklaşan CONFIRMED randevu için reminder servisi 2 kez çağrıldığında
    event_key="APPOINTMENT_REMINDER_24H" ile sadece 1 bildirim üretilmelidir.
    """
    admin_a = ornek_kullanicilar["admin_a"]
    hasta_a_prof = ornek_kullanicilar["hasta_a_profili"]

    doktor_a = Doctor(clinic_id=admin_a.clinic_id, first_name="Bülent", last_name="Ceylan", specialty="Pedodonti", is_active=True)
    hizmet_a = Service(clinic_id=admin_a.clinic_id, name="Temizlik", duration_minutes=30, is_active=True)
    test_db.add_all([doktor_a, hizmet_a])
    test_db.commit()

    # Önümüzdeki 12 saat içinde CONFIRMED randevu
    start_time = datetime.now(timezone.utc) + timedelta(hours=12)
    randevu = Appointment(
        clinic_id=admin_a.clinic_id,
        patient_id=hasta_a_prof.id,
        doctor_id=doktor_a.id,
        service_id=hizmet_a.id,
        start_datetime=start_time,
        end_datetime=start_time + timedelta(minutes=30),
        status=AppointmentStatus.CONFIRMED,
    )
    test_db.add(randevu)
    test_db.commit()

    # 1. Çağrı
    ilk_sayi = gonderilmesi_gereken_hatirlatmalari_islem(test_db, window_hours=24)
    assert ilk_sayi >= 1

    # Bildirim veritabanına yazıldı mı kontrol et (Her bir aktif kanal için 1 kayıt, toplam 3)
    bildirimler = (
        test_db.query(Notification)
        .filter(
            Notification.appointment_id == randevu.id,
            Notification.event_key == "APPOINTMENT_REMINDER_24H",
        )
        .all()
    )
    assert len(bildirimler) == 3

    # 2. Çağrı (İdempotent olmalı, yeni bildirim eklememeli)
    ikinci_sayi = gonderilmesi_gereken_hatirlatmalari_islem(test_db, window_hours=24)
    assert ikinci_sayi == 0

    bildirimler_tekrar = (
        test_db.query(Notification)
        .filter(
            Notification.appointment_id == randevu.id,
            Notification.event_key == "APPOINTMENT_REMINDER_24H",
        )
        .all()
    )
    assert len(bildirimler_tekrar) == 3

"""
Phase 9: Patient Communication, Production Readiness & Hardening Tests.

Bu test modülü Phase 9 mimari gereksinimlerini doğrular:
1. Çoklu Kanal Desteği (IN_APP, EMAIL, SMS) ve Tekil Bildirim Kaydı Eşleşmesi
2. İdempotency (UNIQUE(clinic_id, event_key, channel)) Eşitsizlik Denetimi
3. Durum Makinesi (State Machine) Kuralları (PENDING -> SENT/FAILED, FAILED -> RETRYING -> SENT/FAILED, SENT retry engeli)
4. Dış Sağlayıcı Hata ve Yeniden Deneme (Retry) Simülasyonu
5. Hasta İletişim Tercihleri (Channels Suppression)
6. Multi-Tenant İzolasyonu Denetimi
7. Sağlık ve Hazırlık Kontrolleri (/health 200, /ready DB hatasında 503)
8. Üretim Yapılandırması (Production Config Validation) Güvenlik Doğrulaması
9. Hassas Veri Gizleme ve Log Maskeleme
"""

from datetime import datetime, timedelta, timezone
import pytest
from unittest.mock import MagicMock, patch
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.main import app
from app.core.config import Settings
from app.models.appointment import Appointment, AppointmentStatus
from app.models.notification import Notification, NotificationChannel, NotificationStatus
from app.models.patient import Patient
from app.models.patient_preference import PatientPreference
from app.models.user import User, UserRole
from app.models.doctor import Doctor
from app.models.service import Service
from app.services import notification_service, patient_preference_service, reminder_service
from app.services.notification_provider import (
    NotificationProvider,
    NotificationProviderResult,
    EmailNotificationProvider,
    SmsNotificationProvider,
    ProviderRegistry,
)


@pytest.fixture
def test_setup_patient_and_appointment(test_db, ornek_kullanicilar):
    admin = ornek_kullanicilar["admin_a"]
    hasta_prof = ornek_kullanicilar["hasta_a_profili"]
    hasta_user = ornek_kullanicilar["hasta_a"]

    doktor = Doctor(
        clinic_id=admin.clinic_id,
        first_name="Mehmet",
        last_name="Öz",
        specialty="Ortodonti",
        is_active=True,
    )
    hizmet = Service(
        clinic_id=admin.clinic_id,
        name="Tel Tedavisi",
        duration_minutes=45,
        is_active=True,
    )
    test_db.add_all([doktor, hizmet])
    test_db.commit()

    start_dt = datetime.now(timezone.utc) + timedelta(days=2)
    randevu = Appointment(
        clinic_id=admin.clinic_id,
        patient_id=hasta_prof.id,
        doctor_id=doktor.id,
        service_id=hizmet.id,
        start_datetime=start_dt,
        end_datetime=start_dt + timedelta(minutes=45),
        status=AppointmentStatus.CONFIRMED,
    )
    test_db.add(randevu)
    test_db.commit()

    return {
        "admin": admin,
        "hasta_user": hasta_user,
        "hasta_prof": hasta_prof,
        "doktor": doktor,
        "hizmet": hizmet,
        "randevu": randevu,
    }


def test_ayni_etkinlik_coklu_kanal_bildirimi_uretir(test_db, test_setup_patient_and_appointment):
    """
    1. Test: Tek bir domain etkinliği hasta tüm tercihleri aktifken
    IN_APP, EMAIL ve SMS kanalları için 3 ayrı veritabanı bildirimi üretmelidir.
    """
    setup = test_setup_patient_and_appointment
    randevu = setup["randevu"]
    admin = setup["admin"]

    pref = patient_preference_service.get_patient_preference(test_db, setup["hasta_prof"])
    pref.email_enabled = True
    pref.sms_enabled = True
    pref.in_app_enabled = True
    test_db.commit()

    bildirimler = notification_service.dispatch_appointment_event(
        db=test_db,
        appointment=randevu,
        event_type="created",
        title="Randevu Oluşturuldu",
        body="Randevunuz başarıyla oluşturuldu.",
    )
    test_db.commit()

    kanallar = {b.channel for b in bildirimler}
    assert NotificationChannel.IN_APP.value in kanallar
    assert NotificationChannel.EMAIL.value in kanallar
    assert NotificationChannel.SMS.value in kanallar
    assert len(bildirimler) == 3


def test_mukerrer_etkinlik_kanal_engellemesi(test_db, test_setup_patient_and_appointment):
    """
    2. Test: Aynı event_key ve kanal kombinasyonunda ikinci çağrı duplicate kaydı üretmemelidir.
    """
    setup = test_setup_patient_and_appointment
    randevu = setup["randevu"]
    event_key = f"appointment:{randevu.id}:confirmed"

    # 1. Çağrı
    ilk_bildirimler = notification_service.dispatch_appointment_event(
        db=test_db,
        appointment=randevu,
        event_type="confirmed",
        title="Randevu Onaylandı",
        body="Randevunuz onaylandı.",
        custom_event_key=event_key,
    )
    test_db.commit()
    ilk_sayi = len(ilk_bildirimler)

    # 2. Çağrı (Aynı event_key)
    ikinci_bildirimler = notification_service.dispatch_appointment_event(
        db=test_db,
        appointment=randevu,
        event_type="confirmed",
        title="Randevu Onaylandı",
        body="Randevunuz onaylandı.",
        custom_event_key=event_key,
    )
    test_db.commit()

    # Toplam veritabanı kayıt sayısı değişmemeli
    db_kayitlar = (
        test_db.query(Notification)
        .filter(Notification.event_key == event_key)
        .all()
    )
    assert len(db_kayitlar) == ilk_sayi


def test_sent_bildirimin_yeniden_denenmesi_reddedilir(test_db, test_setup_patient_and_appointment):
    """
    3. Test: SENT durumundaki bir bildirimin yeniden denenmesi HTTP 400 ile reddedilmelidir.
    """
    setup = test_setup_patient_and_appointment
    admin = setup["admin"]

    sent_notif = Notification(
        clinic_id=admin.clinic_id,
        user_id=setup["hasta_user"].id,
        title="Test",
        body="Test Body",
        channel=NotificationChannel.IN_APP.value,
        status=NotificationStatus.SENT.value,
        attempt_count=1,
    )
    test_db.add(sent_notif)
    test_db.commit()

    with pytest.raises(HTTPException) as exc_info:
        notification_service.retry_notification(
            db=test_db,
            notification_id=sent_notif.id,
            actor_user=admin,
        )
    assert exc_info.value.status_code == 400
    assert "SENT" in exc_info.value.detail


def test_saglayici_hatasi_ve_basarili_retry(test_db, test_setup_patient_and_appointment):
    """
    4. Test: Dış sağlayıcı arızalandığında bildirim FAILED durumuna geçmeli,
    sağlayıcı düzeldiğinde Admin retry işlemi ile RETRYING -> SENT durumuna güncellenmelidir.
    """
    setup = test_setup_patient_and_appointment
    admin = setup["admin"]

    # Hatalı e-posta sağlayıcısı tanımı
    faulty_registry = ProviderRegistry()
    faulty_registry.register(NotificationChannel.EMAIL.value, EmailNotificationProvider(should_fail=True, fail_reason="Connection refused"))

    notif = Notification(
        clinic_id=admin.clinic_id,
        user_id=setup["hasta_user"].id,
        title="E-Posta Test",
        body="Test İçerik",
        channel=NotificationChannel.EMAIL.value,
        status=NotificationStatus.PENDING.value,
        recipient="hasta@test.com",
        attempt_count=0,
    )
    test_db.add(notif)
    test_db.commit()

    # Dış teslimat çağrısı
    notification_service.deliver_pending_notifications(test_db, [notif], registry=faulty_registry)
    assert notif.status == NotificationStatus.FAILED.value
    assert notif.failure_reason == "Connection refused"

    # Düzelmiş sağlayıcı ile retry
    working_registry = ProviderRegistry()
    working_registry.register(NotificationChannel.EMAIL.value, EmailNotificationProvider(should_fail=False))

    guncel = notification_service.retry_notification(
        db=test_db,
        notification_id=notif.id,
        actor_user=admin,
        registry=working_registry,
    )
    assert guncel.status == NotificationStatus.SENT.value
    assert guncel.attempt_count == 2
    assert guncel.failure_reason is None


def test_hasta_tercihleri_pasif_kanali_engeller(test_db, test_setup_patient_and_appointment):
    """
    5. Test: Hasta SMS iletişim tercihini kapattığında, domain etkinliği SMS bildirimi ÜRETMEMELİDİR.
    """
    setup = test_setup_patient_and_appointment
    randevu = setup["randevu"]

    pref = patient_preference_service.get_patient_preference(test_db, setup["hasta_prof"])
    pref.sms_enabled = False
    pref.email_enabled = True
    pref.in_app_enabled = True
    test_db.commit()

    bildirimler = notification_service.dispatch_appointment_event(
        db=test_db,
        appointment=randevu,
        event_type="rescheduled",
        title="Randevu Değişti",
        body="Randevu zamanı güncellendi.",
    )
    test_db.commit()

    kanallar = [b.channel for b in bildirimler]
    assert NotificationChannel.SMS.value not in kanallar
    assert NotificationChannel.IN_APP.value in kanallar
    assert NotificationChannel.EMAIL.value in kanallar


def test_tenant_izolasyonu_farkli_klinik_bildirimine_erisimi_engeller(test_db, test_setup_patient_and_appointment, ornek_kullanicilar):
    """
    6. Test: Klinik B yöneticisi Klinik A'nın bildirimini retry edemez.
    """
    setup = test_setup_patient_and_appointment
    admin_b = ornek_kullanicilar["admin_b"]

    notif = Notification(
        clinic_id=setup["admin"].clinic_id,
        user_id=setup["hasta_user"].id,
        title="Klinik A Bildirimi",
        body="Özel",
        channel=NotificationChannel.EMAIL.value,
        status=NotificationStatus.FAILED.value,
    )
    test_db.add(notif)
    test_db.commit()

    with pytest.raises(HTTPException) as exc_info:
        notification_service.retry_notification(
            db=test_db,
            notification_id=notif.id,
            actor_user=admin_b,
        )
    assert exc_info.value.status_code == 403


from app.main import app, veritabani_oturumu_al


def test_ready_uc_noktasi_db_hatasinda_503_doner():
    """
    7. Test: /ready uç noktası DB bağlantı hatasında HTTP 503 döndürmelidir.
    """
    client = TestClient(app)

    def mock_db_failing():
        mock_session = MagicMock()
        mock_session.execute.side_effect = Exception("DB Connection Failed")
        yield mock_session

    app.dependency_overrides[veritabani_oturumu_al] = mock_db_failing
    try:
        response = client.get("/ready")
        assert response.status_code == 503
        assert response.json()["status"] == "unhealthy"
    finally:
        app.dependency_overrides.clear()


def test_production_insecure_config_startup_fails():
    """
    8. Test: ENVIRONMENT=production iken varsayılan SECRET_KEY kullanılırsa ValueError fırlatılmalıdır.
    """
    bad_settings = Settings(
        ENVIRONMENT="production",
        SECRET_KEY="09d25e094faa6ca2556c818166b7a9563b93f7099f6f0f4caa6cf63b88e8d3e7",
    )
    with pytest.raises(ValueError) as exc_info:
        bad_settings.validate_production_config()
    assert "Production environment cannot use default SECRET_KEY" in str(exc_info.value)


def test_alici_maskeleme_yardimcisi():
    """
    9. Test: mask_recipient_value e-posta ve telefon numaralarını doğru biçimde maskelemelidir.
    """
    from app.schemas.notification import mask_recipient_value

    assert mask_recipient_value("utku.enes@example.com") == "u*******s@example.com"
    assert mask_recipient_value("+905551234567") == "+905*****4567"
    assert mask_recipient_value(None) is None

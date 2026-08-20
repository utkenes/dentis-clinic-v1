"""
Denetim İzi (Audit Logs) ve Atomik Kayıt Testleri.

Bu modül denetim loglarının veritabanı işlemlerinde atomik kaydolduğunu,
ADMIN ve STAFF erişim yetkilerini ve tenant izolasyonunu test eder.
"""

from datetime import datetime, timedelta, timezone
from fastapi import status
from app.core.security import erisim_tokeni_olustur
from app.models.appointment import Appointment, AppointmentStatus
from app.models.doctor import Doctor
from app.models.service import Service


def token_header_al(user):
    token = erisim_tokeni_olustur(veri={"sub": str(user.id), "role": user.role.value, "clinic_id": user.clinic_id})
    return {"Authorization": f"Bearer {token}"}


def test_randevu_durum_degisikligi_audit_log_olusturur(client, test_db, ornek_kullanicilar):
    """
    Randevu durumu güncellendiğinde aynı veritabanı işleminde atomik audit log oluşmalıdır.
    """
    admin_a = ornek_kullanicilar["admin_a"]
    hasta_a_prof = ornek_kullanicilar["hasta_a_profili"]

    doktor_a = Doctor(clinic_id=admin_a.clinic_id, first_name="Ali", last_name="Can", specialty="Ortodonti", is_active=True)
    hizmet_a = Service(clinic_id=admin_a.clinic_id, name="Dolgu", duration_minutes=30, is_active=True)
    test_db.add_all([doktor_a, hizmet_a])
    test_db.commit()

    now = datetime.now(timezone.utc) + timedelta(days=3)
    randevu = Appointment(
        clinic_id=admin_a.clinic_id,
        patient_id=hasta_a_prof.id,
        doctor_id=doktor_a.id,
        service_id=hizmet_a.id,
        start_datetime=now,
        end_datetime=now + timedelta(minutes=30),
        status=AppointmentStatus.PENDING,
    )
    test_db.add(randevu)
    test_db.commit()

    # Admin status update
    res = client.patch(
        f"/api/v1/admin/appointments/{randevu.id}/status",
        json={"status": "CONFIRMED"},
        headers=token_header_al(admin_a),
    )
    assert res.status_code == status.HTTP_200_OK

    # Audit log endpoint kontrolü (ADMIN)
    res_audit = client.get("/api/v1/admin/audit-logs", headers=token_header_al(admin_a))
    assert res_audit.status_code == status.HTTP_200_OK
    logs = res_audit.json()
    assert len(logs) >= 1
    latest_log = logs[0]
    assert latest_log["action"] == "APPOINTMENT_STATUS_UPDATE"
    assert latest_log["entity_type"] == "appointment"
    assert latest_log["entity_id"] == randevu.id
    assert latest_log["old_values"] == {"status": "PENDING"}
    assert latest_log["new_values"] == {"status": "CONFIRMED"}


def test_personel_audit_log_listeleyemez(client, ornek_kullanicilar):
    """
    STAFF rolündeki kullanıcı audit logları görüntüleyemez (403 Forbidden).
    """
    staff_a = ornek_kullanicilar["staff_a"]
    res = client.get("/api/v1/admin/audit-logs", headers=token_header_al(staff_a))
    assert res.status_code == status.HTTP_403_FORBIDDEN


def test_capraz_tenant_audit_log_erisim_engellenir(client, test_db, ornek_kullanicilar):
    """
    Klinik B admin kullanıcısı Klinik A audit loglarını göremez.
    """
    admin_a = ornek_kullanicilar["admin_a"]
    admin_b = ornek_kullanicilar["admin_b"]

    res_a = client.get("/api/v1/admin/audit-logs", headers=token_header_al(admin_a))
    res_b = client.get("/api/v1/admin/audit-logs", headers=token_header_al(admin_b))

    assert res_a.status_code == status.HTTP_200_OK
    assert res_b.status_code == status.HTTP_200_OK

    for log in res_b.json():
        assert log["clinic_id"] == admin_b.clinic_id

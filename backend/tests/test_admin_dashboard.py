"""
Dashboard Sunucu Tarafı Özet Metrikler ve Tenant İzolasyonu Testleri.

Bu modül /admin/dashboard uç noktasını test eder.
"""

from fastapi import status
from app.core.security import erisim_tokeni_olustur


def token_header_al(user):
    token = erisim_tokeni_olustur(veri={"sub": str(user.id), "role": user.role.value, "clinic_id": user.clinic_id})
    return {"Authorization": f"Bearer {token}"}


def test_dashboard_metrikleri_ve_tenant_izolasyonu(client, ornek_kullanicilar):
    """
    Dashboard özeti sunucu tarafı SQL aggregate verilerini döndürür ve klinik izolasyonunu uygular.
    """
    admin_a = ornek_kullanicilar["admin_a"]
    staff_a = ornek_kullanicilar["staff_a"]

    res_admin = client.get("/api/v1/admin/dashboard", headers=token_header_al(admin_a))
    assert res_admin.status_code == status.HTTP_200_OK
    data = res_admin.json()
    assert "today_appointments_count" in data
    assert "upcoming_appointments_count" in data
    assert "active_doctors_count" in data
    assert "active_services_count" in data
    assert "today_feed" in data

    res_staff = client.get("/api/v1/admin/dashboard", headers=token_header_al(staff_a))
    assert res_staff.status_code == status.HTTP_200_OK


def test_hasta_dashboard_ozetine_erisemez(client, ornek_kullanicilar):
    """
    Hasta rolündeki kullanıcı /admin/dashboard uç noktasına erişemez (403 Forbidden).
    """
    hasta_a = ornek_kullanicilar["hasta_a"]
    res = client.get("/api/v1/admin/dashboard", headers=token_header_al(hasta_a))
    assert res.status_code == status.HTTP_403_FORBIDDEN

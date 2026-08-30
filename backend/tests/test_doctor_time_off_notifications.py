"""
Phase 13.4 - Doktor İzin Talebi Admin Bildirimleri ve Admin İnceleme Testleri.
"""

from datetime import datetime, timezone, timedelta
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.user import User, UserRole
from app.models.doctor import Doctor
from app.models.notification import Notification, NotificationChannel
from app.models.schedule import TimeOffStatus
from app.core.security import sifre_hashle, erisim_tokeni_olustur


def test_doctor_time_off_creates_admin_notification(client: TestClient, test_db: Session):
    db = test_db

    # 1. Admin 1 (Klinik 1) ve Admin 2 (Klinik 2)
    admin_user1 = User(
        clinic_id=1,
        email="admin_clinic1_timeoff@baldental.com",
        password_hash=sifre_hashle("Pass123!"),
        role=UserRole.ADMIN,
        is_active=True,
    )
    admin_user2 = User(
        clinic_id=2,
        email="admin_clinic2_timeoff@baldental.com",
        password_hash=sifre_hashle("Pass123!"),
        role=UserRole.ADMIN,
        is_active=True,
    )
    db.add_all([admin_user1, admin_user2])
    db.flush()

    # 2. Doktor (Klinik 1)
    doc_user = User(
        clinic_id=1,
        email="doctor_timeoff_notif@baldental.com",
        password_hash=sifre_hashle("Pass123!"),
        role=UserRole.DOCTOR,
        is_active=True,
    )
    db.add(doc_user)
    db.flush()

    doctor = Doctor(
        clinic_id=1,
        user_id=doc_user.id,
        first_name="Kemal",
        last_name="İzinli",
        specialty="Cerrahi",
        is_active=True,
    )
    db.add(doctor)
    db.commit()

    token = erisim_tokeni_olustur({"sub": str(doc_user.id), "role": doc_user.role.value, "clinic_id": 1})
    headers = {"Authorization": f"Bearer {token}"}

    start_at = (datetime.now(timezone.utc) + timedelta(days=5)).isoformat()
    end_at = (datetime.now(timezone.utc) + timedelta(days=7)).isoformat()

    # Doktor izin talebi oluşturur
    payload = {
        "start_at": start_at,
        "end_at": end_at,
        "reason": "Kongre Katılımı",
    }
    resp = client.post("/api/v1/doctor/time-off-requests", json=payload, headers=headers)
    assert resp.status_code == 201, resp.text
    to_id = resp.json()["id"]

    # 3. Bildirim Kontrolü: Klinik 1 Admin'e bildirim ulaşmalı, Klinik 2 Admin'e ulaşmamalı!
    notif_admin1 = (
        db.query(Notification)
        .filter(
            Notification.user_id == admin_user1.id,
            Notification.clinic_id == 1,
            Notification.event_key == f"doctor_time_off:{to_id}:created",
        )
        .first()
    )
    assert notif_admin1 is not None, "Klinik 1 Admin kullanıcısına izin talebi bildirimi oluşturulmalıdır"
    assert "Kemal İzinli" in notif_admin1.title or "Kemal" in notif_admin1.title

    notif_admin2 = (
        db.query(Notification)
        .filter(
            Notification.user_id == admin_user2.id,
            Notification.event_key == f"doctor_time_off:{to_id}:created",
        )
        .first()
    )
    assert notif_admin2 is None, "Farklı klinikteki Admin kullanıcısına bildirim GİTMEMELİDİR"


def test_admin_doctor_time_off_list_and_review(client: TestClient, test_db: Session):
    db = test_db

    admin_user = User(
        clinic_id=1,
        email="admin_review_timeoff@baldental.com",
        password_hash=sifre_hashle("Pass123!"),
        role=UserRole.ADMIN,
        is_active=True,
    )
    doc_user = User(
        clinic_id=1,
        email="doctor_review_timeoff@baldental.com",
        password_hash=sifre_hashle("Pass123!"),
        role=UserRole.DOCTOR,
        is_active=True,
    )
    db.add_all([admin_user, doc_user])
    db.flush()

    doctor = Doctor(
        clinic_id=1,
        user_id=doc_user.id,
        first_name="Zeynep",
        last_name="Testİzin",
        specialty="Endodonti",
        is_active=True,
    )
    db.add(doctor)
    db.commit()

    # Doktor izin oluşturur
    doc_token = erisim_tokeni_olustur({"sub": str(doc_user.id), "role": doc_user.role.value, "clinic_id": 1})
    doc_headers = {"Authorization": f"Bearer {doc_token}"}
    start_at = (datetime.now(timezone.utc) + timedelta(days=10)).isoformat()
    end_at = (datetime.now(timezone.utc) + timedelta(days=12)).isoformat()

    res_create = client.post("/api/v1/doctor/time-off-requests", json={"start_at": start_at, "end_at": end_at, "reason": "Yıllık İzin"}, headers=doc_headers)
    assert res_create.status_code == 201
    time_off_id = res_create.json()["id"]

    # Admin doktorun izin taleplerini sorgular (GET /api/v1/admin/doctors/{doctor_id}/time-off-requests)
    admin_token = erisim_tokeni_olustur({"sub": str(admin_user.id), "role": admin_user.role.value, "clinic_id": 1})
    admin_headers = {"Authorization": f"Bearer {admin_token}"}

    res_list = client.get(f"/api/v1/admin/doctors/{doctor.id}/time-off-requests", headers=admin_headers)
    assert res_list.status_code == 200, res_list.text
    items = res_list.json()
    assert len(items) >= 1
    assert items[0]["id"] == time_off_id
    assert items[0]["status"] == "PENDING"

    # Admin izni onaylar (PATCH /api/v1/admin/doctors/time-off-requests/{time_off_id}/review)
    res_review = client.patch(
        f"/api/v1/admin/doctors/time-off-requests/{time_off_id}/review",
        json={"status": "APPROVED"},
        headers=admin_headers,
    )
    assert res_review.status_code == 200, res_review.text
    assert res_review.json()["status"] == "APPROVED"

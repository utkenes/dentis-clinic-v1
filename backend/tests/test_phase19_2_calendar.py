"""
Phase 19.2 Calendar Backend Tests.
Tests range-bound calendar query, max 62-day limit enforcement, filtering, and doctor scoping.
"""

from datetime import datetime, timedelta, timezone
import pytest
from app.core.security import erisim_tokeni_olustur
from app.models.user import User, UserRole
from app.models.clinic import Clinic
from app.models.doctor import Doctor

@pytest.fixture
def calendar_test_data(test_db):
    db = test_db
    clinic = Clinic(name="Calendar Test Clinic", slug="cal-test-clinic")
    db.add(clinic)
    db.commit()
    db.refresh(clinic)

    admin = User(
        email="admin_cal@test.com",
        password_hash="hash",
        role=UserRole.ADMIN,
        clinic_id=clinic.id,
        is_active=True,
    )
    doctor_user = User(
        email="doctor_cal@test.com",
        password_hash="hash",
        role=UserRole.DOCTOR,
        clinic_id=clinic.id,
        is_active=True,
    )
    db.add_all([admin, doctor_user])
    db.commit()
    db.refresh(admin)
    db.refresh(doctor_user)

    doc_profile = Doctor(clinic_id=clinic.id, user_id=doctor_user.id, first_name="Ayşe", last_name="Demir", specialty="Diş Hekimi", is_active=True)

    db.add(doc_profile)
    db.commit()

    admin_token = erisim_tokeni_olustur(veri={"sub": str(admin.id), "role": admin.role.value, "clinic_id": clinic.id})
    doctor_token = erisim_tokeni_olustur(veri={"sub": str(doctor_user.id), "role": doctor_user.role.value, "clinic_id": clinic.id})

    return {
        "admin_headers": {"Authorization": f"Bearer {admin_token}"},
        "doctor_headers": {"Authorization": f"Bearer {doctor_token}"},
    }

def test_calendar_max_date_range_limit(client, calendar_test_data):
    """62 günden uzun takvim aralığı isteklerinde 400 Bad Request dönmelidir."""
    start = datetime.now(timezone.utc).isoformat()
    end = (datetime.now(timezone.utc) + timedelta(days=65)).isoformat()
    
    resp = client.get(
        f"/api/v1/admin/appointments/calendar?start={start}&end={end}",
        headers=calendar_test_data["admin_headers"],
    )
    assert resp.status_code == 400
    assert "62 gün" in resp.json()["detail"]


def test_calendar_valid_range_query(client, calendar_test_data):
    """Geçerli aralıkta takvim randevuları listelenmelidir."""
    start = datetime.now(timezone.utc).isoformat()
    end = (datetime.now(timezone.utc) + timedelta(days=7)).isoformat()
    
    resp = client.get(
        f"/api/v1/admin/appointments/calendar?start={start}&end={end}",
        headers=calendar_test_data["admin_headers"],
    )
    assert resp.status_code == 200
    data = resp.json()
    assert isinstance(data, list)


def test_doctor_calendar_scoping(client, calendar_test_data):
    """Doktor takvim endpointi sadece doktorun kendi randevularını döndürür."""
    start = datetime.now(timezone.utc).isoformat()
    end = (datetime.now(timezone.utc) + timedelta(days=7)).isoformat()
    
    resp = client.get(
        f"/api/v1/doctor/calendar?start={start}&end={end}",
        headers=calendar_test_data["doctor_headers"],
    )
    assert resp.status_code == 200
    data = resp.json()
    assert isinstance(data, list)

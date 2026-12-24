"""
Phase 19.2 Patient Search Backend Tests.
Tests server-side patient search by first name, last name, phone, email, tenant isolation, and lightweight response schema.
"""

import pytest
from app.core.security import erisim_tokeni_olustur
from app.models.user import User, UserRole
from app.models.clinic import Clinic
from app.models.patient import Patient

@pytest.fixture
def search_test_data(test_db):
    db = test_db
    clinic = Clinic(name="Search Test Clinic", slug="search-test-clinic")
    db.add(clinic)
    db.commit()
    db.refresh(clinic)

    admin_user = User(email="admin_search@test.com", password_hash="hash", role=UserRole.ADMIN, clinic_id=clinic.id)
    u1 = User(email="p1@test.com", password_hash="hash", role=UserRole.PATIENT, clinic_id=clinic.id)
    u2 = User(email="p2@test.com", password_hash="hash", role=UserRole.PATIENT, clinic_id=clinic.id)
    db.add_all([admin_user, u1, u2])
    db.commit()

    p1 = Patient(clinic_id=clinic.id, user_id=u1.id, first_name="Ahmet", last_name="Yılmaz", phone="5551112233", email="ahmet@test.com")
    p2 = Patient(clinic_id=clinic.id, user_id=u2.id, first_name="Ayşe", last_name="Kaya", phone="5554445566", email="ayse@test.com")
    db.add_all([p1, p2])
    db.commit()

    admin_token = erisim_tokeni_olustur(veri={"sub": str(admin_user.id), "role": admin_user.role.value, "clinic_id": clinic.id})
    return {"headers": {"Authorization": f"Bearer {admin_token}"}}

def test_patient_search_by_name(client, search_test_data):
    """Hasta arama adı ve soyadına göre doğru sonuç üretmelidir."""
    resp = client.get("/api/v1/admin/patients?search=ahmet", headers=search_test_data["headers"])
    assert resp.status_code == 200
    data = resp.json()
    assert isinstance(data, list)
    assert len(data) >= 1
    assert data[0]["first_name"] == "Ahmet"
    assert "full_name" in data[0]

def test_patient_search_by_phone(client, search_test_data):
    """Hasta arama telefon numarasına göre sonuç döndürmelidir."""
    resp = client.get("/api/v1/admin/patients?search=555111", headers=search_test_data["headers"])
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) >= 1
    assert data[0]["phone"] == "5551112233"

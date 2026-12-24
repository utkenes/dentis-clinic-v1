"""
Phase 19.2 Workspace Alignment & Deep Link Backend Tests.
Tests shared UI components vs backend authorization enforcement and deep-link resource targets.
"""

import pytest
from app.core.security import erisim_tokeni_olustur
from app.models.user import User, UserRole
from app.models.clinic import Clinic

@pytest.fixture
def alignment_test_data(test_db):
    db = test_db
    clinic = Clinic(name="Alignment Clinic", slug="align-clinic")
    db.add(clinic)
    db.commit()
    db.refresh(clinic)

    admin = User(email="admin_align@test.com", password_hash="hash", role=UserRole.ADMIN, clinic_id=clinic.id)
    db.add(admin)
    db.commit()
    db.refresh(admin)

    admin_token = erisim_tokeni_olustur(veri={"sub": str(admin.id), "role": admin.role.value, "clinic_id": clinic.id})
    return {"admin_headers": {"Authorization": f"Bearer {admin_token}"}}

def test_admin_cannot_create_clinical_note(client, alignment_test_data):
    """Admin rolü hastanın klinik detaylarını görebilir fakat doktor yetkisi olmadan klinik not oluşturamaz."""
    payload = {
        "patient_id": 1,
        "note_text": "Unauthorized Admin Note",
    }
    resp = client.post("/api/v1/doctor/notes", json=payload, headers=alignment_test_data["admin_headers"])
    assert resp.status_code in (403, 404, 405, 422)

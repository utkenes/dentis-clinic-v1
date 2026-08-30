import pytest
from sqlalchemy.orm import Session

from seed_demo_data import seed_rich_demo_data
from app.models.clinic import Clinic
from app.models.user import User, UserRole
from app.models.doctor import Doctor
from app.models.patient import Patient
from app.models.appointment import Appointment


def test_rich_demo_seed_idempotency(test_db: Session):
    db = test_db
    """
    python seed.py ve seed_rich_demo_data(db) fonksiyonunun 2 kez çalıştırılmasının
    tamamen deterministik ve idempotent olduğunu (kayıt çoğaltmadığını) doğrular.
    """
    # 1. İlk Çalıştırma
    seed_rich_demo_data(db)

    count_clinic_1 = db.query(Clinic).count()
    count_doctors_1 = db.query(Doctor).count()
    count_patients_1 = db.query(Patient).count()
    count_appointments_1 = db.query(Appointment).count()

    # 2. İkinci Çalıştırma (Üst Üste)
    seed_rich_demo_data(db)

    count_clinic_2 = db.query(Clinic).count()
    count_doctors_2 = db.query(Doctor).count()
    count_patients_2 = db.query(Patient).count()
    count_appointments_2 = db.query(Appointment).count()

    # İdempotentlik Doğrulaması: Sayılar birebir aynı kalmalı!
    assert count_clinic_1 == count_clinic_2
    assert count_doctors_1 == count_doctors_2
    assert count_patients_1 == count_patients_2
    assert count_appointments_1 == count_appointments_2

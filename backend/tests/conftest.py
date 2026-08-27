"""
Pytest Test Yapılandırması ve Ortak Fixture'lar.
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from app.db.base import Base
from app.db.session import veritabani_oturumu_al
from app.main import app
from app.models.clinic import Clinic
from app.models.user import User, UserRole
from app.models.patient import Patient
from app.core.security import sifre_hashle

# Test veritabanı için StaticPool ile SQLite bellek içi (in-memory) veritabanı kullanılır
SQLALCHEMY_TEST_DATABASE_URL = "sqlite:///:memory:"

engine = create_engine(
    SQLALCHEMY_TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(scope="function")
def test_db():
    """
    Her test fonksiyonu için temiz bir SQLite veritabanı tablosu oluşturur ve kapatır.
    """
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="function")
def client(test_db):
    """
    FastAPI TestClient örneği sunar. Veritabanı oturumunu test_db fixture'ı ile ezmektedir.
    """
    def _override_veritabani_oturumu_al():
        try:
            yield test_db
        finally:
            pass

    app.dependency_overrides[veritabani_oturumu_al] = _override_veritabani_oturumu_al
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def ornek_klinikler(test_db):
    """
    Testler için iki farklı klinik oluşturur (Klinik A ve Klinik B).
    """
    klinik_a = Clinic(name="Klinik A Dental", slug="klinik-a", registration_code="KLINIK-A-CODE", primary_color="#0EA5E9")
    klinik_b = Clinic(name="Klinik B Dental", slug="klinik-b", registration_code="KLINIK-B-CODE", primary_color="#10B981")
    test_db.add_all([klinik_a, klinik_b])
    test_db.commit()
    test_db.refresh(klinik_a)
    test_db.refresh(klinik_b)
    return {"klinik_a": klinik_a, "klinik_b": klinik_b}



@pytest.fixture
def ornek_kullanicilar(test_db, ornek_klinikler):
    """
    Klinik A ve Klinik B için PATIENT, STAFF, ADMIN rolündeki kullanıcıları hazırlar.
    """
    klinik_a = ornek_klinikler["klinik_a"]
    klinik_b = ornek_klinikler["klinik_b"]

    # Klinik A Kullanıcıları
    hasta_a_user = User(
        clinic_id=klinik_a.id,
        email="hasta_a@klinika.com",
        password_hash=sifre_hashle("Sifre123!"),
        role=UserRole.PATIENT,
    )
    staff_a_user = User(
        clinic_id=klinik_a.id,
        email="staff_a@klinika.com",
        password_hash=sifre_hashle("Sifre123!"),
        role=UserRole.STAFF,
    )
    admin_a_user = User(
        clinic_id=klinik_a.id,
        email="admin_a@klinika.com",
        password_hash=sifre_hashle("Sifre123!"),
        role=UserRole.ADMIN,
    )

    # Klinik B Kullanıcıları
    hasta_b_user = User(
        clinic_id=klinik_b.id,
        email="hasta_b@klinikb.com",
        password_hash=sifre_hashle("Sifre123!"),
        role=UserRole.PATIENT,
    )
    admin_b_user = User(
        clinic_id=klinik_b.id,
        email="admin_b@klinikb.com",
        password_hash=sifre_hashle("Sifre123!"),
        role=UserRole.ADMIN,
    )

    test_db.add_all([hasta_a_user, staff_a_user, admin_a_user, hasta_b_user, admin_b_user])
    test_db.flush()

    hasta_a_profili = Patient(
        clinic_id=klinik_a.id,
        user_id=hasta_a_user.id,
        first_name="Ali",
        last_name="Can",
        phone="05320001122",
        email="hasta_a@klinika.com",
    )
    hasta_b_profili = Patient(
        clinic_id=klinik_b.id,
        user_id=hasta_b_user.id,
        first_name="Banu",
        last_name="Yıldız",
        phone="05320003344",
        email="hasta_b@klinikb.com",
    )
    test_db.add_all([hasta_a_profili, hasta_b_profili])
    test_db.commit()

    return {
        "hasta_a": hasta_a_user,
        "staff_a": staff_a_user,
        "admin_a": admin_a_user,
        "hasta_b": hasta_b_user,
        "admin_b": admin_b_user,
        "hasta_a_profili": hasta_a_profili,
        "hasta_b_profili": hasta_b_profili,
    }

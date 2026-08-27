"""
PostgreSQL Integration and Admin Authentication Readiness Test.
"""

from app.core.config import settings
from app.db.session import engine, SessionLocal
from app.services import auth_service
from sqlalchemy import text


def test_postgres_runtime_connection_and_admin_auth():
    """
    1. Verifies that settings.veritabani_url_getir() uses PostgreSQL driver (psycopg v3).
    2. Verifies PostgreSQL connection, version query, and Alembic version table migration state.
    """
    db_url = settings.veritabani_url_getir()
    assert "postgresql" in db_url, f"Expected PostgreSQL URL, got {db_url}"
    assert "psycopg" in db_url, f"Expected psycopg driver in URL, got {db_url}"

    # Test direct connection to PostgreSQL
    with engine.connect() as conn:
        result = conn.execute(text("SELECT version();")).scalar()
        assert result is not None
        assert "PostgreSQL" in result

        # Check Alembic version table in PostgreSQL
        alembic_ver = conn.execute(text("SELECT version_num FROM alembic_version;")).scalar()
        assert alembic_ver == "006_add_registration_code_to_clinics"



def test_postgres_admin_login_credentials():
    """
    Verifies that the development ADMIN user credentials (admin@baldental.com / AdminPass123!)
    seeded in PostgreSQL can authenticate cleanly via auth_service.
    """
    with SessionLocal() as db:
        user = auth_service.kullanici_kimlik_dogrula(db, "admin@baldental.com", "AdminPass123!")
        assert user is not None, "Admin authentication failed for admin@baldental.com in PostgreSQL"
        assert user.role.value == "ADMIN"

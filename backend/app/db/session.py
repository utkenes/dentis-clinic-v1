"""
Veritabanı Bağlantı ve Oturum (Session) Sağlayıcısı.

Bu modül SQLAlchemy engine ve oturum yönetimini sağlar.
FastAPI bağımlılık enjeksiyonu (Dependency Injection) için veritabani_oturumu_al jeneratörünü sunar.
"""

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.core.config import settings

# Veritabanı sürücüsü bağlantı havuzu yapılandırması
veritabani_url = settings.veritabani_url_getir()

# SQLite test/yerel çalışma desteği için connect_args kontrolü
connect_args = {}
if veritabani_url.startswith("sqlite"):
    connect_args["check_same_thread"] = False

engine = create_engine(
    veritabani_url,
    pool_pre_ping=True,
    echo=False,
    connect_args=connect_args,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def veritabani_oturumu_al():
    """
    Her API isteği için bağımsız bir veritabanı oturumu oluşturur
    ve istek tamamlandığında otomatik olarak kapatır.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# Geriye dönük uyumluluk için alias
get_db = veritabani_oturumu_al

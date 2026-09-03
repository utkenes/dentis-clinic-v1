"""
Uygulama Yapılandırma ve Çevre Değişkenleri Yönetimi.

Bu modül, veritabanı bağlantı dizesi, JWT gizli anahtarı, token geçerlilik süreleri
ve CORS izinleri gibi uygulama genelindeki ayarları Pydantic Settings kullanarak yönetir.
"""

from typing import List, Union
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    PROJECT_NAME: str = "Dental Clinic Platform API"
    API_V1_STR: str = "/api/v1"
    ENVIRONMENT: str = "development"

    # Güvenlik ve JWT Yapılandırması
    SECRET_KEY: str = "09d25e094faa6ca2556c818166b7a9563b93f7099f6f0f4caa6cf63b88e8d3e7"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24 saat (1 gün)

    # Veritabanı Yapılandırması
    POSTGRES_SERVER: str = "localhost"
    POSTGRES_USER: str = "dentis"
    POSTGRES_PASSWORD: str = "dentis"
    POSTGRES_DB: str = "dentis"
    POSTGRES_PORT: str = "5432"
    DATABASE_URL: Union[str, None] = None

    # CORS ve Güvenilir Sunucu Yapılandırması
    CORS_ORIGINS: Union[str, List[str]] = "http://localhost:5173,http://localhost:3000,http://127.0.0.1:5173,*"
    BACKEND_CORS_ORIGINS: List[str] = ["*"]
    ALLOWED_HOSTS: List[str] = ["*"]

    def cors_origins_listesi(self) -> List[str]:
        """
        CORS_ORIGINS çevre değişkeninden virgülle ayrılmış origin listesini veya '*' değerini döner.
        """
        if isinstance(self.CORS_ORIGINS, list):
            return self.CORS_ORIGINS
        if isinstance(self.CORS_ORIGINS, str) and self.CORS_ORIGINS.strip():
            if self.CORS_ORIGINS.strip() == "*":
                return ["*"]
            return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]
        return ["*"]

    # Phase 18 Security Hardening Settings
    AUTH_MAX_FAILED_ATTEMPTS: int = 5
    AUTH_LOCKOUT_MINUTES: int = 15
    PASSWORD_RESET_TOKEN_EXPIRE_HOURS: int = 2
    MAX_UPLOAD_SIZE_MB: int = 15
    ALLOWED_UPLOAD_EXTENSIONS: List[str] = ["pdf", "jpg", "jpeg", "png", "dcm"]
    ALLOWED_UPLOAD_MIME_TYPES: List[str] = [
        "application/pdf",
        "image/jpeg",
        "image/png",
        "application/dicom",
        "application/octet-stream",
    ]
    SECURITY_SCANNER_PROVIDER: str = "noop"  # 'noop', 'clamav', 'cloud'

    # Oran Sınırlama (Rate Limiting)
    RATE_LIMIT_PER_MINUTE: int = 60

    # Korumalı Kayıt Gizli Anahtarları (Protected Registration Secrets)
    ADMIN_REGISTRATION_ID: Union[str, None] = "dev-admin-secret-2026"
    STAFF_REGISTRATION_ID: Union[str, None] = "dev-staff-secret-2026"

    def veritabani_url_getir(self) -> str:
        """
        Geçerli veritabanı bağlantı dizesini döndürür.
        Öncelikle DATABASE_URL çevre değişkenini kontrol eder,
        tanımlı değilse PostgreSQL varsayılan dizesini oluşturur.
        """
        if self.DATABASE_URL:
            return self.DATABASE_URL
        return f"postgresql+psycopg://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}@{self.POSTGRES_SERVER}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"

    def validate_production_config(self) -> None:
        """
        Üretim (production) ortamında zorunlu yapılandırma kontrollerini yürütür.
        Varsayılan geliştirme anahtarları kullanılıyorsa uygulama başlatılmasını engeller.
        """
        if self.ENVIRONMENT.lower() == "production":
            DEFAULT_SECRET = "09d25e094faa6ca2556c818166b7a9563b93f7099f6f0f4caa6cf63b88e8d3e7"
            if self.SECRET_KEY == DEFAULT_SECRET:
                raise ValueError("CRITICAL CONFIGURATION ERROR: Production environment cannot use default SECRET_KEY!")
            if self.POSTGRES_PASSWORD in ("dentis", "postgres", "postgrespassword") and not self.DATABASE_URL:
                raise ValueError("CRITICAL CONFIGURATION ERROR: Production environment cannot use default POSTGRES_PASSWORD!")
            
            # Wildcard CORS check in production
            origins = self.cors_origins_listesi()
            if "*" in origins:
                raise ValueError("CRITICAL CONFIGURATION ERROR: Wildcard origins ('*') are forbidden in production with credentials!")

            # NoOp Scanner check in production
            if self.SECURITY_SCANNER_PROVIDER.lower() == "noop":
                raise ValueError("CRITICAL CONFIGURATION ERROR: NoOpFileSecurityScanner is strictly forbidden in production!")

    model_config = SettingsConfigDict(case_sensitive=True, env_file=".env")


settings = Settings()



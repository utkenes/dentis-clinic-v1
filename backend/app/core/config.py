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

    # Güvenlik ve JWT Yapılandırması
    SECRET_KEY: str = "09d25e094faa6ca2556c818166b7a9563b93f7099f6f0f4caa6cf63b88e8d3e7"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24 saat (1 gün)

    # Veritabanı Yapılandırması
    POSTGRES_SERVER: str = "localhost"
    POSTGRES_USER: str = "postgres"
    POSTGRES_PASSWORD: str = "postgrespassword"
    POSTGRES_DB: str = "dental_db"
    POSTGRES_PORT: str = "5432"
    DATABASE_URL: Union[str, None] = None

    # CORS İzin Verilen Kökenler
    BACKEND_CORS_ORIGINS: List[str] = ["*"]

    def veritabani_url_getir(self) -> str:
        """
        Geçerli veritabanı bağlantı dizesini döndürür.
        Öncelikle DATABASE_URL çevre değişkenini kontrol eder,
        tanımlı değilse PostgreSQL varsayılan dizesini oluşturur.
        """
        if self.DATABASE_URL:
            return self.DATABASE_URL
        return f"postgresql://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}@{self.POSTGRES_SERVER}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"

    model_config = SettingsConfigDict(case_sensitive=True, env_file=".env")


settings = Settings()

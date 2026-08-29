"""
Kimlik Doğrulama ve Kayıt İstek/Yanıt Şemaları.
"""

from typing import Optional
from pydantic import BaseModel, EmailStr, ConfigDict
from app.models.user import UserRole
from app.schemas.patient import PatientResponse


class KullaniciKayitIstegi(BaseModel):
    """
    Yeni hasta kaydı isteği.
    Güvenlik: role alanı şemadan kaldırılmıştır; tüm halka açık kayıtlar PATIENT rolü ile oluşturulur.
    Güvenlik: clinic_id dışarıdan kabul edilmez, clinic_code opsiyoneldir.
    """
    first_name: str
    last_name: str
    email: EmailStr
    password: str
    clinic_code: Optional[str] = None
    phone: Optional[str] = None


# Geriye dönük uyumluluk için alias
HastaKayitIstegi = KullaniciKayitIstegi


class GirisIstegi(BaseModel):
    """
    Kullanıcı giriş isteği (Hasta, Personel veya Admin).
    """
    email: EmailStr
    password: str
    clinic_id: Optional[int] = None


class KullaniciProfilCevabi(BaseModel):
    """
    GET /auth/me uç noktasından dönen kullanıcı profili yanıtı.
    """
    id: int
    email: EmailStr
    role: UserRole
    clinic_id: Optional[int]
    is_active: bool
    patient_profile: Optional[PatientResponse] = None

    model_config = ConfigDict(from_attributes=True)

"""
Kimlik Doğrulama ve Kayıt İstek/Yanıt Şemaları.
"""

from typing import Optional
from pydantic import BaseModel, EmailStr, ConfigDict
from app.models.user import UserRole
from app.schemas.patient import PatientResponse


class HastaKayitIstegi(BaseModel):
    """
    Mobil uygulama üzerinden yeni hasta kaydı isteği.
    """
    first_name: str
    last_name: str
    phone: str
    email: EmailStr
    password: str
    clinic_id: Optional[int] = None
    clinic_slug: Optional[str] = None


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

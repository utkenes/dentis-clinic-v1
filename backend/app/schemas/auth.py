"""
Kimlik Doğrulama ve Kayıt İstek/Yanıt Şemaları.
"""

from typing import Optional
from pydantic import BaseModel, EmailStr, ConfigDict
from app.models.user import UserRole
from app.schemas.patient import PatientResponse


class KullaniciKayitIstegi(BaseModel):
    """
    Yeni kullanıcı kaydı isteği (Hasta, Personel veya Admin).
    Güvenlik: clinic_id ve clinic_slug dışarıdan kabul edilmez.
    Klinik ilişkilendirmesi yalnızca sunucu tarafında doğrulanmış `clinic_code` ile yapılır.
    """
    first_name: str
    last_name: str
    email: EmailStr
    password: str
    role: UserRole = UserRole.PATIENT
    clinic_code: Optional[str] = None
    admin_registration_id: Optional[str] = None
    staff_registration_id: Optional[str] = None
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

"""
Randevu Pydantic Şemaları.
"""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict
from app.models.appointment import AppointmentStatus
from app.schemas.doctor import DoktorCevabi
from app.schemas.service import HizmetCevabi
from app.schemas.patient import PatientResponse


class RandevuOlusturIstegi(BaseModel):
    """
    Hastanın yeni randevu oluşturma isteği.
    Güvenlik: patient_id ve clinic_id istemciden zorunlu alınmaz, doğrulanan JWT kullanıcısından türetilir.
    """
    clinic_id: Optional[int] = None
    doctor_id: int
    service_id: int
    start_datetime: datetime
    notes: Optional[str] = None


class RandevuDurumGuncelleIstegi(BaseModel):
    """
    Personel veya Admin tarafından randevu durumunu güncelleme isteği.
    """
    status: AppointmentStatus


class RandevuCevabi(BaseModel):
    """
    Randevu detay yanıtı.
    """
    id: int
    clinic_id: int
    patient_id: int
    doctor_id: int
    service_id: int
    start_datetime: datetime
    end_datetime: datetime
    status: AppointmentStatus
    notes: Optional[str] = None
    cancelled_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime

    # Özet nesne ilişkileri
    doctor: Optional[DoktorCevabi] = None
    service: Optional[HizmetCevabi] = None
    patient: Optional[PatientResponse] = None

    model_config = ConfigDict(from_attributes=True)

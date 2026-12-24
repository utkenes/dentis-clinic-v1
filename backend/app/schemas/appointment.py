"""
Randevu Pydantic Şemaları.
"""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict
from app.models.appointment import AppointmentStatus, CancellationReason
from app.schemas.doctor import DoktorCevabi
from app.schemas.service import HizmetCevabi
from app.schemas.patient import PatientResponse


class RandevuOlusturIstegi(BaseModel):
    """
    Hastanın veya Personelin yeni randevu oluşturma isteği.
    """
    clinic_id: Optional[int] = None
    patient_id: Optional[int] = None
    doctor_id: int
    service_id: int
    start_datetime: datetime
    end_datetime: Optional[datetime] = None
    notes: Optional[str] = None
    is_admin_override: Optional[bool] = False
    override_reason: Optional[str] = None


class AppointmentRescheduleRequest(BaseModel):
    """
    Randevu yeniden planlama (reschedule) isteği.
    """
    new_start_datetime: datetime
    new_end_datetime: Optional[datetime] = None
    reschedule_reason: str
    is_admin_override: Optional[bool] = False
    override_reason: Optional[str] = None


class AppointmentCancelRequest(BaseModel):
    """
    Randevu iptal isteği (Gerekçe ve not içerir).
    """
    cancellation_reason: CancellationReason
    cancellation_note: Optional[str] = None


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

    # Reschedule & Cancellation & Override fields
    rescheduled_from_appointment_id: Optional[int] = None
    reschedule_reason: Optional[str] = None
    rescheduled_at: Optional[datetime] = None
    rescheduled_by_user_id: Optional[int] = None

    cancelled_at: Optional[datetime] = None
    cancellation_reason: Optional[str] = None
    cancelled_by_user_id: Optional[int] = None
    cancelled_by_role: Optional[str] = None

    is_admin_override: Optional[bool] = False
    override_reason: Optional[str] = None

    created_at: datetime
    updated_at: datetime

    # Özet nesne ilişkileri
    doctor: Optional[DoktorCevabi] = None
    service: Optional[HizmetCevabi] = None
    patient: Optional[PatientResponse] = None

    model_config = ConfigDict(from_attributes=True)


class CalendarEventResponse(BaseModel):
    id: int
    clinic_id: int
    patient_id: int
    patient_name: str
    doctor_id: int
    doctor_name: str
    service_id: int
    service_name: str
    room_id: Optional[int] = None
    room_name: Optional[str] = None
    start: datetime
    end: datetime
    status: AppointmentStatus

    model_config = ConfigDict(from_attributes=True)

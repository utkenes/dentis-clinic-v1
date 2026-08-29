"""
Doktor Hızlı Randevu ve Hasta Arama/Oluşturma Şemaları.
"""

from datetime import date as DateType, time as TimeType, datetime
from typing import Optional, List
from pydantic import BaseModel, EmailStr, ConfigDict
from app.models.patient_intake import IntakeStatus


class QuickPatientCreate(BaseModel):
    first_name: str
    last_name: str
    phone: str
    email: Optional[EmailStr] = None
    date_of_birth: Optional[DateType] = None
    notes: Optional[str] = None


class PatientSearchResult(BaseModel):
    id: int
    first_name: str
    last_name: str
    phone: str
    email: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class DoctorSlotResponse(BaseModel):
    start_time: str
    end_time: str
    is_available: bool = True


class DoctorQuickAppointmentCreate(BaseModel):
    patient_id: int
    service_id: int
    date: DateType
    start_time: str  # Format: "HH:MM"
    notes: Optional[str] = None


class DoctorQuickAppointmentResponse(BaseModel):
    id: int
    clinic_id: int
    doctor_id: int
    patient_id: int
    service_id: int
    date: DateType
    start_time: TimeType
    end_time: TimeType
    status: str
    intake_status: IntakeStatus = IntakeStatus.NOT_STARTED
    notes: Optional[str] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

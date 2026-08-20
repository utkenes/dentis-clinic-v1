"""
Hasta Profili Pydantic Şemaları.
"""

from datetime import datetime
from pydantic import BaseModel, EmailStr, ConfigDict


class PatientBase(BaseModel):
    first_name: str
    last_name: str
    phone: str
    email: EmailStr


class PatientCreate(PatientBase):
    clinic_id: int
    user_id: int


class PatientResponse(PatientBase):
    id: int
    clinic_id: int
    user_id: int
    appointment_count: int = 0
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

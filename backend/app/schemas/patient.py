"""
Hasta Profili Pydantic Şemaları.
"""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, EmailStr, ConfigDict


from typing import Optional, List
from pydantic import BaseModel, EmailStr, ConfigDict


class PatientBase(BaseModel):
    first_name: str
    last_name: str
    phone: str
    email: EmailStr
    date_of_birth: Optional[str] = None
    identity_number: Optional[str] = None


class PatientCreate(PatientBase):
    clinic_id: int
    user_id: int


class PatientUpdate(BaseModel):
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    phone: Optional[str] = None
    date_of_birth: Optional[str] = None
    identity_number: Optional[str] = None


class PatientMergeRequest(BaseModel):
    primary_patient_id: int
    secondary_patient_id: int


class PatientDuplicateMatch(BaseModel):
    match_reason: str  # phone | email | identity_number | name_dob
    primary_patient: "PatientResponse"
    duplicate_patient: "PatientResponse"


class PatientResponse(PatientBase):
    id: int
    clinic_id: int
    user_id: int
    appointment_count: int = 0
    is_archived: bool = False
    merged_into_patient_id: Optional[int] = None
    merged_at: Optional[datetime] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class PatientSearchResponse(BaseModel):
    id: int
    clinic_id: int
    user_id: int
    first_name: str
    last_name: str
    full_name: str
    phone: str
    email: str
    patient_number: Optional[str] = None
    appointment_count: int = 0
    last_visit: Optional[datetime] = None
    next_appointment: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)




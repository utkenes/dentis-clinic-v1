"""
Doktor Hasta Çalışma Alanı ve Yönetici Personel Yönetimi Pydantic Şemaları.
"""

from datetime import datetime, date
from typing import List, Optional, Any
from pydantic import BaseModel, EmailStr, ConfigDict
from app.models.user import UserRole
from app.models.patient_intake import IntakeStatus


class DoctorPatientListItem(BaseModel):
    id: int
    first_name: str
    last_name: str
    phone: str
    email: Optional[str] = None
    date_of_birth: Optional[str] = None
    last_appointment: Optional[datetime] = None
    next_appointment: Optional[datetime] = None
    latest_procedure: Optional[str] = None
    has_intake_warning: bool = False
    intake_status: IntakeStatus = IntakeStatus.NOT_STARTED
    document_count: int = 0

    model_config = ConfigDict(from_attributes=True)


class DoctorPatientListResponse(BaseModel):
    items: List[DoctorPatientListItem]
    total: int
    page: int
    page_size: int


class PatientOverviewResponse(BaseModel):
    id: int
    clinic_id: int
    first_name: str
    last_name: str
    phone: str
    email: Optional[str] = None
    date_of_birth: Optional[str] = None
    allergies: Optional[str] = None
    special_conditions: Optional[str] = None
    medical_warnings: List[str] = []
    medications: Optional[str] = None
    latest_intake_status: IntakeStatus = IntakeStatus.NOT_STARTED
    next_appointment: Optional[Any] = None
    active_treatment_plan_summary: Optional[str] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class StaffListItemResponse(BaseModel):
    id: int
    clinic_id: Optional[int] = None
    email: EmailStr
    role: UserRole
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class StaffUpdateInput(BaseModel):
    email: Optional[EmailStr] = None
    is_active: Optional[bool] = None


class StaffStatusUpdateInput(BaseModel):
    is_active: bool


class StaffPasswordResetInput(BaseModel):
    new_password: str

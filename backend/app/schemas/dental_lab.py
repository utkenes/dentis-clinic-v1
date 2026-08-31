from datetime import datetime, date
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, EmailStr
from app.models.dental_lab import LabJobType, LabJobStatus
from app.schemas.doctor import DoktorCevabi
from app.schemas.patient import PatientResponse


class DentalLabCreateInput(BaseModel):
    name: str
    contact_name: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[EmailStr] = None
    address: Optional[str] = None
    notes: Optional[str] = None
    is_active: Optional[bool] = True


class DentalLabUpdateInput(BaseModel):
    name: Optional[str] = None
    contact_name: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[EmailStr] = None
    address: Optional[str] = None
    notes: Optional[str] = None
    is_active: Optional[bool] = None


class DentalLabResponse(BaseModel):
    id: int
    clinic_id: int
    name: str
    contact_name: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    address: Optional[str] = None
    notes: Optional[str] = None
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class LabJobCreateInput(BaseModel):
    patient_id: int
    appointment_id: Optional[int] = None
    treatment_plan_id: Optional[int] = None
    procedure_id: Optional[int] = None
    lab_id: Optional[int] = None
    job_type: LabJobType
    tooth_numbers: Optional[str] = None
    material: Optional[str] = None
    shade: Optional[str] = None
    notes: Optional[str] = None
    expected_return_date: Optional[date] = None


class LabJobUpdateInput(BaseModel):
    lab_id: Optional[int] = None
    job_type: Optional[LabJobType] = None
    tooth_numbers: Optional[str] = None
    material: Optional[str] = None
    shade: Optional[str] = None
    notes: Optional[str] = None
    expected_return_date: Optional[date] = None


class LabJobStatusUpdateInput(BaseModel):
    status: LabJobStatus
    notes: Optional[str] = None


class LabJobResponse(BaseModel):
    id: int
    clinic_id: int
    patient_id: int
    doctor_id: int
    appointment_id: Optional[int] = None
    treatment_plan_id: Optional[int] = None
    procedure_id: Optional[int] = None
    lab_id: Optional[int] = None
    job_type: LabJobType
    status: LabJobStatus
    is_overdue: bool = False
    patient_status_text: str = ""
    tooth_numbers: Optional[str] = None
    material: Optional[str] = None
    shade: Optional[str] = None
    notes: Optional[str] = None
    sent_at: Optional[datetime] = None
    expected_return_date: Optional[date] = None
    returned_at: Optional[datetime] = None
    delivered_at: Optional[datetime] = None
    created_by_user_id: int
    created_at: datetime
    updated_at: datetime

    doctor: Optional[DoktorCevabi] = None
    patient: Optional[PatientResponse] = None
    lab: Optional[DentalLabResponse] = None

    model_config = ConfigDict(from_attributes=True)


class LabJobMetricsResponse(BaseModel):
    total_count: int = 0
    pending_count: int = 0
    in_progress_count: int = 0
    returned_today_count: int = 0
    due_today_count: int = 0
    overdue_count: int = 0
    rework_count: int = 0
    ready_for_patient_count: int = 0

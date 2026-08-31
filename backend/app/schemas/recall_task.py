from datetime import datetime, date
from typing import Optional
from pydantic import BaseModel, ConfigDict
from app.models.recall_task import RecallType, RecallStatus, TaskStatus, PriorityLevel
from app.schemas.doctor import DoktorCevabi
from app.schemas.patient import PatientResponse
from app.schemas.user import UserResponse


class RecallCreateInput(BaseModel):
    patient_id: int
    doctor_id: Optional[int] = None
    source_appointment_id: Optional[int] = None
    source_procedure_id: Optional[int] = None
    recall_type: RecallType = RecallType.ROUTINE_CHECKUP
    due_date: date
    priority: PriorityLevel = PriorityLevel.NORMAL
    notes: Optional[str] = None


class RecallStatusUpdateInput(BaseModel):
    status: RecallStatus
    appointment_id: Optional[int] = None
    notes: Optional[str] = None


class RecallResponse(BaseModel):
    id: int
    clinic_id: int
    patient_id: int
    doctor_id: Optional[int] = None
    source_appointment_id: Optional[int] = None
    source_procedure_id: Optional[int] = None
    appointment_id: Optional[int] = None
    recall_type: RecallType
    due_date: date
    is_overdue: bool = False
    status: RecallStatus
    priority: PriorityLevel
    notes: Optional[str] = None
    completed_at: Optional[datetime] = None
    completed_by_user_id: Optional[int] = None
    created_by_user_id: int
    created_at: datetime
    updated_at: datetime

    doctor: Optional[DoktorCevabi] = None
    patient: Optional[PatientResponse] = None
    created_by_user: Optional[UserResponse] = None

    model_config = ConfigDict(from_attributes=True)


class ClinicalTaskCreateInput(BaseModel):
    patient_id: Optional[int] = None
    appointment_id: Optional[int] = None
    doctor_id: Optional[int] = None
    lab_job_id: Optional[int] = None
    assigned_user_id: Optional[int] = None
    title: str
    description: Optional[str] = None
    priority: PriorityLevel = PriorityLevel.NORMAL
    due_date: Optional[date] = None


class ClinicalTaskStatusUpdateInput(BaseModel):
    status: TaskStatus
    assigned_user_id: Optional[int] = None
    description: Optional[str] = None


class ClinicalTaskResponse(BaseModel):
    id: int
    clinic_id: int
    patient_id: Optional[int] = None
    appointment_id: Optional[int] = None
    doctor_id: Optional[int] = None
    lab_job_id: Optional[int] = None
    assigned_user_id: Optional[int] = None
    title: str
    description: Optional[str] = None
    status: TaskStatus
    priority: PriorityLevel
    due_date: Optional[date] = None
    is_overdue: bool = False
    completed_at: Optional[datetime] = None
    created_by_user_id: int
    created_at: datetime
    updated_at: datetime

    patient: Optional[PatientResponse] = None
    doctor: Optional[DoktorCevabi] = None
    assigned_user: Optional[UserResponse] = None
    created_by_user: Optional[UserResponse] = None

    model_config = ConfigDict(from_attributes=True)

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict
from app.schemas.doctor import DoktorCevabi
from app.schemas.patient import PatientResponse


class InstructionTemplateCreateInput(BaseModel):
    title: str
    procedure_type: Optional[str] = None
    content: str
    is_active: Optional[bool] = True


class InstructionTemplateUpdateInput(BaseModel):
    title: Optional[str] = None
    procedure_type: Optional[str] = None
    content: Optional[str] = None
    is_active: Optional[bool] = None


class InstructionTemplateResponse(BaseModel):
    id: int
    clinic_id: int
    title: str
    procedure_type: Optional[str] = None
    content: str
    is_active: bool
    created_by_user_id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class PatientInstructionCreateInput(BaseModel):
    appointment_id: Optional[int] = None
    procedure_id: Optional[int] = None
    template_id: Optional[int] = None
    title: str
    content_snapshot: str


class PatientInstructionResponse(BaseModel):
    id: int
    clinic_id: int
    patient_id: int
    doctor_id: int
    appointment_id: Optional[int] = None
    procedure_id: Optional[int] = None
    template_id: Optional[int] = None
    title: str
    content_snapshot: str
    issued_at: datetime
    created_by_user_id: int
    created_at: datetime

    doctor: Optional[DoktorCevabi] = None
    patient: Optional[PatientResponse] = None

    model_config = ConfigDict(from_attributes=True)

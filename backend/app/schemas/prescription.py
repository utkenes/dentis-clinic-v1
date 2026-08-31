from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, ConfigDict
from app.models.prescription import PrescriptionStatus
from app.schemas.doctor import DoktorCevabi
from app.schemas.patient import PatientResponse


class PrescriptionItemInput(BaseModel):
    medication_name: str
    dosage: str
    route: Optional[str] = "oral"
    frequency: str
    duration: str
    instructions: Optional[str] = None
    sort_order: Optional[int] = 0


class PrescriptionItemResponse(BaseModel):
    id: int
    prescription_id: int
    medication_name: str
    dosage: str
    route: Optional[str] = None
    frequency: str
    duration: str
    instructions: Optional[str] = None
    sort_order: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class PrescriptionCreateInput(BaseModel):
    appointment_id: Optional[int] = None
    notes: Optional[str] = None
    items: List[PrescriptionItemInput]


class PrescriptionUpdateInput(BaseModel):
    notes: Optional[str] = None
    items: Optional[List[PrescriptionItemInput]] = None


class PrescriptionResponse(BaseModel):
    id: int
    clinic_id: int
    patient_id: int
    doctor_id: int
    appointment_id: Optional[int] = None
    created_by_user_id: int
    status: PrescriptionStatus
    notes: Optional[str] = None
    issued_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime

    doctor: Optional[DoktorCevabi] = None
    patient: Optional[PatientResponse] = None
    items: List[PrescriptionItemResponse] = []

    model_config = ConfigDict(from_attributes=True)

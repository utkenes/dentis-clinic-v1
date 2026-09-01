from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, ConfigDict
from app.models.consent import ConsentType, ConsentStatus


class ConsentTemplateCreate(BaseModel):
    name: str
    consent_type: ConsentType
    content: str


class ConsentTemplateUpdate(BaseModel):
    name: Optional[str] = None
    consent_type: Optional[ConsentType] = None
    content: Optional[str] = None
    is_active: Optional[bool] = None


class ConsentTemplateResponse(BaseModel):
    id: int
    clinic_id: int
    name: str
    consent_type: ConsentType
    content: str
    version: int
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class IssueConsentRequest(BaseModel):
    patient_id: int
    template_id: int
    appointment_id: Optional[int] = None


class ConsentDecisionRequest(BaseModel):
    status: ConsentStatus  # ACCEPTED or DECLINED
    patient_name_snapshot: Optional[str] = None
    decision_metadata: Optional[str] = None


class PatientConsentResponse(BaseModel):
    id: int
    clinic_id: int
    patient_id: int
    appointment_id: Optional[int] = None
    template_id: int
    template_version: int
    content_snapshot: str
    status: ConsentStatus
    accepted_at: Optional[datetime] = None
    declined_at: Optional[datetime] = None
    accepted_by_user_id: Optional[int] = None
    patient_name_snapshot: Optional[str] = None
    decision_metadata: Optional[str] = None
    created_at: datetime

    template: Optional[ConsentTemplateResponse] = None

    model_config = ConfigDict(from_attributes=True)

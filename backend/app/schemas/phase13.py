import json
from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, ConfigDict, field_validator
from app.models.patient_intake import IntakeStatus
from app.models.clinical_document import DocumentType
from app.models.consent import ConsentType, ConsentStatus


def _parse_json_if_str(v: Any) -> Optional[Dict[str, Any]]:
    if v is None:
        return None
    if isinstance(v, str):
        try:
            return json.loads(v)
        except Exception:
            return {}
    if isinstance(v, dict):
        return v
    return None


# ==========================================
# 1. PATIENT INTAKE SCHEMAS
# ==========================================

class PatientIntakePayload(BaseModel):
    personal_info: Optional[Dict[str, Any]] = None
    medical_history: Optional[Dict[str, Any]] = None
    medications: Optional[Dict[str, Any]] = None
    allergies: Optional[Dict[str, Any]] = None
    special_conditions: Optional[Dict[str, Any]] = None
    dental_complaint: Optional[Dict[str, Any]] = None
    lifestyle: Optional[Dict[str, Any]] = None


class PatientIntakeResponse(BaseModel):
    id: int
    clinic_id: int
    patient_id: int
    appointment_id: int
    status: IntakeStatus
    version: int
    previous_version_id: Optional[int] = None
    personal_info: Optional[Dict[str, Any]] = None
    medical_history: Optional[Dict[str, Any]] = None
    medications: Optional[Dict[str, Any]] = None
    allergies: Optional[Dict[str, Any]] = None
    special_conditions: Optional[Dict[str, Any]] = None
    dental_complaint: Optional[Dict[str, Any]] = None
    lifestyle: Optional[Dict[str, Any]] = None
    submitted_at: Optional[datetime] = None
    reviewed_at: Optional[datetime] = None
    reviewed_by_doctor_id: Optional[int] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)

    @field_validator(
        "personal_info",
        "medical_history",
        "medications",
        "allergies",
        "special_conditions",
        "dental_complaint",
        "lifestyle",
        mode="before",
    )
    def parse_json_fields(cls, v: Any) -> Optional[Dict[str, Any]]:
        return _parse_json_if_str(v)


class IntakeWarningsResponse(BaseModel):
    has_allergies: bool
    has_blood_thinners: bool
    has_diabetes: bool
    has_heart_disease: bool
    is_pregnant: bool
    warning_list: List[str]


# ==========================================
# 2. CLINICAL DOCUMENT SCHEMAS
# ==========================================

class ClinicalDocumentUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    patient_visible: Optional[bool] = None
    tooth_number: Optional[str] = None


class ClinicalDocumentResponse(BaseModel):
    id: int
    clinic_id: int
    patient_id: int
    appointment_id: Optional[int] = None
    doctor_id: Optional[int] = None
    uploaded_by_user_id: int
    document_type: DocumentType
    title: str
    description: Optional[str] = None
    file_name: str
    storage_key: str
    mime_type: str
    file_size: int
    checksum_sha256: str
    document_date: datetime
    patient_visible: bool
    tooth_number: Optional[str] = None
    is_deleted: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ==========================================
# 3. CONSENT TEMPLATE & RECORD SCHEMAS
# ==========================================

class ConsentTemplateCreate(BaseModel):
    name: str
    consent_type: ConsentType
    content: str


class ConsentTemplateUpdate(BaseModel):
    name: Optional[str] = None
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


class PatientConsentAssign(BaseModel):
    template_id: int
    appointment_id: Optional[int] = None


class PatientConsentRespond(BaseModel):
    action: str  # ACCEPT or DECLINE
    patient_name_snapshot: Optional[str] = None
    ip_or_device_metadata: Optional[str] = None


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
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ==========================================
# 4. UNIFIED TIMELINE EVENT SCHEMA
# ==========================================

class TimelineEvent(BaseModel):
    id: str
    event_type: str  # APPOINTMENT, INTAKE, DOCUMENT, PROCEDURE, NOTE, CONSENT
    title: str
    description: Optional[str] = None
    timestamp: datetime
    metadata: Optional[Dict[str, Any]] = None

from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, ConfigDict, Field, field_validator


class FindingType(str, Enum):
    HEALTHY = "healthy"
    CARIES = "caries"
    FILLING = "filling"
    CROWN = "crown"
    IMPLANT = "implant"
    MISSING = "missing"
    EXTRACTION_REQUIRED = "extraction_required"
    ROOT_CANAL = "root_canal"
    BRIDGE = "bridge"
    FRACTURE = "fracture"
    PERIODONTAL_ISSUE = "periodontal_issue"
    OTHER = "other"


class ToothSurface(str, Enum):
    MESIAL = "mesial"
    DISTAL = "distal"
    OCCLUSAL = "occlusal"
    BUCCAL = "buccal"
    LINGUAL = "lingual"
    FACIAL = "facial"
    INCISAL = "incisal"


class TreatmentPlanStatus(str, Enum):
    DRAFT = "DRAFT"
    ACTIVE = "ACTIVE"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"


class TreatmentPlanItemStatus(str, Enum):
    PLANNED = "PLANNED"
    APPROVED = "APPROVED"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"


class ClinicalNoteType(str, Enum):
    GENERAL = "GENERAL"
    EXAMINATION = "EXAMINATION"
    DIAGNOSIS = "DIAGNOSIS"
    TREATMENT = "TREATMENT"
    FOLLOW_UP = "FOLLOW_UP"


def validate_fdi_tooth_number(tooth_number: Optional[int]) -> Optional[int]:
    """
    Validates FDI two-digit tooth notation.
    Permanent teeth: 11-18, 21-28, 31-38, 41-48
    Deciduous teeth: 51-55, 61-65, 71-75, 81-85
    """
    if tooth_number is None:
        return None
    valid_ranges = [
        (11, 18), (21, 28), (31, 38), (41, 48),
        (51, 55), (61, 65), (71, 75), (81, 85)
    ]
    if not any(start <= tooth_number <= end for start, end in valid_ranges):
        raise ValueError(f"Geçersiz FDI diş numarası: {tooth_number}. Geçerli kalıcı (11-18, 21-28, 31-38, 41-48) veya süt dişleri (51-55, 61-65, 71-75, 81-85) giriniz.")
    return tooth_number


class ClinicalRecordResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    clinic_id: int
    patient_id: int
    created_at: datetime
    updated_at: datetime


class ToothFindingCreate(BaseModel):
    tooth_number: int
    finding_type: FindingType
    surface: Optional[ToothSurface] = None
    notes: Optional[str] = None

    @field_validator("tooth_number")
    def validate_tooth(cls, v: int) -> int:
        res = validate_fdi_tooth_number(v)
        assert res is not None
        return res


class ToothFindingUpdate(BaseModel):
    finding_type: Optional[FindingType] = None
    surface: Optional[ToothSurface] = None
    notes: Optional[str] = None
    status: Optional[str] = None


class ToothFindingResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    clinic_id: int
    patient_id: int
    clinical_record_id: int
    tooth_number: int
    finding_type: str
    surface: Optional[str] = None
    notes: Optional[str] = None
    status: str
    created_by_user_id: int
    created_at: datetime
    updated_at: datetime


class TreatmentPlanItemCreate(BaseModel):
    tooth_number: Optional[int] = None
    service_id: Optional[int] = None
    procedure_name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    estimated_cost: Optional[Decimal] = None
    sequence_order: int = 1

    @field_validator("tooth_number")
    def validate_tooth(cls, v: Optional[int]) -> Optional[int]:
        return validate_fdi_tooth_number(v)


class TreatmentPlanItemUpdate(BaseModel):
    tooth_number: Optional[int] = None
    service_id: Optional[int] = None
    procedure_name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    status: Optional[TreatmentPlanItemStatus] = None
    estimated_cost: Optional[Decimal] = None
    sequence_order: Optional[int] = None

    @field_validator("tooth_number")
    def validate_tooth(cls, v: Optional[int]) -> Optional[int]:
        return validate_fdi_tooth_number(v)


class TreatmentPlanItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    clinic_id: int
    treatment_plan_id: int
    tooth_number: Optional[int] = None
    service_id: Optional[int] = None
    procedure_name: str
    description: Optional[str] = None
    status: str
    estimated_cost: Optional[Decimal] = None
    sequence_order: int
    created_at: datetime
    updated_at: datetime


class TreatmentPlanCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    items: Optional[List[TreatmentPlanItemCreate]] = None


class TreatmentPlanUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    status: Optional[TreatmentPlanStatus] = None


class TreatmentPlanResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    clinic_id: int
    patient_id: int
    clinical_record_id: int
    title: str
    description: Optional[str] = None
    status: str
    created_by_user_id: int
    created_at: datetime
    updated_at: datetime
    items: List[TreatmentPlanItemResponse] = []


class ClinicalProcedureCreate(BaseModel):
    treatment_plan_item_id: Optional[int] = None
    appointment_id: Optional[int] = None
    doctor_id: Optional[int] = None
    tooth_number: Optional[int] = None
    service_id: Optional[int] = None
    procedure_name: str = Field(..., min_length=1, max_length=255)
    notes: Optional[str] = None
    performed_at: Optional[datetime] = None

    @field_validator("tooth_number")
    def validate_tooth(cls, v: Optional[int]) -> Optional[int]:
        return validate_fdi_tooth_number(v)


class ClinicalProcedureResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    clinic_id: int
    patient_id: int
    clinical_record_id: int
    treatment_plan_item_id: Optional[int] = None
    appointment_id: Optional[int] = None
    doctor_id: Optional[int] = None
    tooth_number: Optional[int] = None
    service_id: Optional[int] = None
    procedure_name: str
    notes: Optional[str] = None
    performed_at: datetime
    performed_by_user_id: int
    created_at: datetime


class ClinicalNoteAmendmentCreate(BaseModel):
    content: str = Field(..., min_length=1)
    reason: str = Field(..., min_length=1)


class ClinicalNoteAmendmentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    clinic_id: int
    clinical_note_id: int
    content: str
    reason: str
    created_by_user_id: int
    created_at: datetime


class ClinicalNoteCreate(BaseModel):
    note_type: ClinicalNoteType = ClinicalNoteType.GENERAL
    content: str = Field(..., min_length=1)


class ClinicalNoteUpdate(BaseModel):
    note_type: Optional[ClinicalNoteType] = None
    content: Optional[str] = Field(None, min_length=1)


class ClinicalNoteResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    clinic_id: int
    patient_id: int
    clinical_record_id: int
    author_user_id: int
    note_type: str
    content: str
    is_finalized: bool = False
    finalized_at: Optional[datetime] = None
    finalized_by_user_id: Optional[int] = None
    created_at: datetime
    updated_at: datetime

    amendments: List[ClinicalNoteAmendmentResponse] = []


class ClinicalHistoryItem(BaseModel):
    id: str
    type: str  # procedure | finding | treatment_plan | note
    date: datetime
    title: str
    description: Optional[str] = None
    tooth_number: Optional[int] = None
    actor_name: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None


class ClinicalHistoryResponse(BaseModel):
    items: List[ClinicalHistoryItem]


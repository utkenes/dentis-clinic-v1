from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict
from app.models.patient_attachment import AttachmentCategory


class PatientAttachmentCreate(BaseModel):
    category: AttachmentCategory = AttachmentCategory.OTHER
    notes: Optional[str] = None


class PatientAttachmentResponse(BaseModel):
    id: int
    clinic_id: int
    patient_id: int
    uploaded_by_user_id: int
    category: AttachmentCategory
    original_filename: str
    storage_key: str
    mime_type: str
    size_bytes: int
    notes: Optional[str] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

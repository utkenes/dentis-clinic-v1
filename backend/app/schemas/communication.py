from datetime import datetime
from typing import Optional, List, Any, Dict
from pydantic import BaseModel, EmailStr, Field
from app.models.communication import CommunicationChannel, CommunicationMessageStatus, AutomationEventType


class CommunicationTemplateBase(BaseModel):
    code: str
    channel: CommunicationChannel
    event_type: str
    name: str
    subject: Optional[str] = None
    body: str
    is_active: bool = True


class CommunicationTemplateCreate(CommunicationTemplateBase):
    pass


class CommunicationTemplateUpdate(BaseModel):
    name: Optional[str] = None
    subject: Optional[str] = None
    body: Optional[str] = None
    is_active: Optional[bool] = None


class CommunicationTemplateResponse(CommunicationTemplateBase):
    id: int
    clinic_id: Optional[int] = None
    is_system: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class CommunicationTemplatePreviewRequest(BaseModel):
    template_id: Optional[int] = None
    body: Optional[str] = None
    sample_context: Optional[Dict[str, str]] = None


class CommunicationAutomationRuleBase(BaseModel):
    event_type: AutomationEventType
    channel: CommunicationChannel
    template_id: int
    offset_minutes: int = 1440  # e.g., 1440 min = 24 hours before
    is_active: bool = True


class CommunicationAutomationRuleCreate(CommunicationAutomationRuleBase):
    pass


class CommunicationAutomationRuleUpdate(BaseModel):
    channel: Optional[CommunicationChannel] = None
    template_id: Optional[int] = None
    offset_minutes: Optional[int] = None
    is_active: Optional[bool] = None


class CommunicationAutomationRuleResponse(CommunicationAutomationRuleBase):
    id: int
    clinic_id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class CommunicationAttemptResponse(BaseModel):
    id: int
    message_id: int
    attempt_number: int
    provider: str
    started_at: datetime
    completed_at: Optional[datetime] = None
    status: str
    provider_message_id: Optional[str] = None
    error_code: Optional[str] = None
    error_message_safe: Optional[str] = None

    class Config:
        from_attributes = True


class CommunicationMessageResponse(BaseModel):
    id: int
    clinic_id: int
    patient_id: int
    appointment_id: Optional[int] = None
    recall_id: Optional[int] = None
    channel: CommunicationChannel
    event_key: Optional[str] = None
    recipient_masked: Optional[str] = None
    subject: Optional[str] = None
    body_snapshot: str
    status: CommunicationMessageStatus
    scheduled_for: datetime
    sent_at: Optional[datetime] = None
    failed_at: Optional[datetime] = None
    processing_started_at: Optional[datetime] = None
    quota_consumed: bool
    failure_reason: Optional[str] = None
    created_at: datetime
    attempts: List[CommunicationAttemptResponse] = []

    class Config:
        from_attributes = True


class ManualMessageSendRequest(BaseModel):
    patient_id: int
    channel: CommunicationChannel
    template_id: int
    appointment_id: Optional[int] = None

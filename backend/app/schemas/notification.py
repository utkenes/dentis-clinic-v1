from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, ConfigDict, field_validator
from app.models.notification import NotificationChannel, NotificationStatus


def mask_recipient_value(val: Optional[str]) -> Optional[str]:
    if not val:
        return val
    if "@" in val:
        parts = val.split("@")
        name = parts[0]
        domain = parts[1]
        if len(name) <= 2:
            masked_name = name[0] + "*"
        else:
            masked_name = name[0] + "*" * (len(name) - 2) + name[-1]
        return f"{masked_name}@{domain}"
    elif len(val) >= 7 and (val.startswith("+") or val.isdigit()):
        # Phone masking: keep first 4 and last 4 chars
        if len(val) <= 8:
            return val[:2] + "****" + val[-2:]
        return val[:4] + "*" * (len(val) - 8) + val[-4:]
    return val


class NotificationResponse(BaseModel):
    id: int
    clinic_id: int
    user_id: int
    appointment_id: Optional[int] = None
    title: str
    body: str
    event_key: Optional[str] = None
    is_read: bool
    channel: str
    status: str
    recipient: Optional[str] = None
    masked_recipient: Optional[str] = None
    attempt_count: int
    last_attempt_at: Optional[datetime] = None
    sent_at: Optional[datetime] = None
    failed_at: Optional[datetime] = None
    failure_reason: Optional[str] = None
    provider_message_id: Optional[str] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

    @field_validator("masked_recipient", mode="before")
    @classmethod
    def compute_masked_recipient(cls, v, info):
        # If explicitly passed, use it, else compute from recipient if available in data
        return v


class NotificationAdminFilter(BaseModel):
    patient_id: Optional[int] = None
    appointment_id: Optional[int] = None
    channel: Optional[NotificationChannel] = None
    status: Optional[NotificationStatus] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    skip: int = 0
    limit: int = 50

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict


class PatientPreferenceBase(BaseModel):
    email_enabled: bool = True
    sms_enabled: bool = True
    in_app_enabled: bool = True
    appointment_reminders_enabled: bool = True


class PatientPreferenceUpdate(BaseModel):
    email_enabled: Optional[bool] = None
    sms_enabled: Optional[bool] = None
    in_app_enabled: Optional[bool] = None
    appointment_reminders_enabled: Optional[bool] = None


class PatientPreferenceResponse(PatientPreferenceBase):
    id: int
    patient_id: int
    clinic_id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)

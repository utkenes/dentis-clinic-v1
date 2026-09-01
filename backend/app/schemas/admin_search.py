from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, ConfigDict
from app.schemas.patient import PatientResponse
from app.schemas.appointment import RandevuCevabi


class AppointmentSummary(BaseModel):
    id: int
    start_datetime: datetime
    end_datetime: datetime
    status: str
    doctor_name: str
    service_name: str

    model_config = ConfigDict(from_attributes=True)


class GlobalSearchResultItem(BaseModel):
    patient: PatientResponse
    last_appointment: Optional[AppointmentSummary] = None
    next_appointment: Optional[AppointmentSummary] = None


class GlobalSearchResponse(BaseModel):
    query: str
    total: int
    page: int
    limit: int
    items: List[GlobalSearchResultItem]

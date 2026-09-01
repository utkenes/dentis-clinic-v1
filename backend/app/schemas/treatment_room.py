from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict


class TreatmentRoomCreateInput(BaseModel):
    name: str
    code: Optional[str] = None
    room_type: Optional[str] = None
    notes: Optional[str] = None


class TreatmentRoomUpdateInput(BaseModel):
    name: Optional[str] = None
    code: Optional[str] = None
    room_type: Optional[str] = None
    is_active: Optional[bool] = None
    notes: Optional[str] = None


class TreatmentRoomResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    clinic_id: int
    name: str
    code: Optional[str] = None
    room_type: Optional[str] = None
    is_active: bool
    notes: Optional[str] = None
    created_at: datetime
    updated_at: datetime

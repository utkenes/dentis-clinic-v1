from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, Field
from app.models.sterilization import InstrumentSetStatus, SterilizationCycleStatus


class InstrumentSetCreateInput(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    code: str = Field(..., min_length=1, max_length=100)
    set_type: Optional[str] = Field(None, max_length=100)
    notes: Optional[str] = None


class InstrumentSetUpdateInput(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    code: Optional[str] = Field(None, max_length=100)
    set_type: Optional[str] = Field(None, max_length=100)
    status: Optional[InstrumentSetStatus] = None
    is_active: Optional[bool] = None
    notes: Optional[str] = None


class InstrumentSetResponse(BaseModel):
    id: int
    clinic_id: int
    name: str
    code: str
    set_type: Optional[str] = None
    status: InstrumentSetStatus
    is_active: bool
    notes: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class InstrumentSetUsageCreateInput(BaseModel):
    instrument_set_id: int
    patient_id: int
    appointment_id: int
    procedure_id: Optional[int] = None


class InstrumentSetUsageResponse(BaseModel):
    id: int
    clinic_id: int
    instrument_set_id: int
    instrument_set_name: Optional[str] = None
    instrument_set_code: Optional[str] = None
    patient_id: int
    appointment_id: int
    procedure_id: Optional[int] = None
    used_by_doctor_id: Optional[int] = None
    started_at: datetime
    completed_at: Optional[datetime] = None
    created_by_user_id: Optional[int] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class SterilizationCycleCreateInput(BaseModel):
    cycle_code: str = Field(..., min_length=1, max_length=100)
    device_name: Optional[str] = Field(None, max_length=255)
    instrument_set_ids: List[int] = []
    notes: Optional[str] = None


class SterilizationCycleItemResponse(BaseModel):
    id: int
    clinic_id: int
    sterilization_cycle_id: int
    instrument_set_id: int
    created_at: datetime
    instrument_set: Optional[InstrumentSetResponse] = None

    model_config = ConfigDict(from_attributes=True)


class SterilizationCycleResponse(BaseModel):
    id: int
    clinic_id: int
    cycle_code: str
    device_name: Optional[str] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    status: SterilizationCycleStatus
    created_by_user_id: Optional[int] = None
    verified_by_user_id: Optional[int] = None
    notes: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    items: List[SterilizationCycleItemResponse] = []

    model_config = ConfigDict(from_attributes=True)


class SterilizationSummaryResponse(BaseModel):
    sterile_ready_count: int = 0
    in_use_count: int = 0
    used_dirty_count: int = 0
    awaiting_sterilization_count: int = 0
    sterilizing_count: int = 0
    out_of_service_count: int = 0
    active_cycles_count: int = 0
    failed_cycles_count: int = 0

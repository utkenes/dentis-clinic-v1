"""
Doktor Portalı ve İzin Süreçleri Pydantic Şemaları.
"""

from datetime import date as date_type, time as time_type, datetime
from typing import Optional, List, Any
from pydantic import BaseModel, Field, ConfigDict
from app.models.schedule import TimeOffStatus
from app.schemas.appointment import RandevuCevabi


class DoctorDashboardResponse(BaseModel):
    today_appointment_count: int = 0
    upcoming_appointment_count: int = 0
    completed_today_count: int = 0
    cancelled_today_count: int = 0
    no_show_count: int = 0
    next_appointment: Optional[RandevuCevabi] = None
    pending_time_off_requests: List["TimeOffRequestResponse"] = []
    upcoming_approved_time_off: List["TimeOffRequestResponse"] = []


class DoctorRescheduleRequest(BaseModel):
    date: str = Field(..., description="Target date YYYY-MM-DD")
    start_time: str = Field(..., description="Target start time HH:MM")
    reason: Optional[str] = Field(None, description="Rescheduling reason")


class DoctorStatusUpdateRequest(BaseModel):
    status: str = Field(..., description="Target status (COMPLETED, NO_SHOW, CANCELLED)")
    reason: Optional[str] = Field(None, description="Optional status change / cancellation reason")


class TimeOffRequestCreate(BaseModel):
    start_at: datetime = Field(..., description="Start datetime")
    end_at: datetime = Field(..., description="End datetime")
    reason: Optional[str] = Field(None, description="Reason for time off")


class TimeOffRequestResponse(BaseModel):
    id: int
    clinic_id: int
    doctor_id: int
    doctor_name: Optional[str] = None
    start_datetime: datetime
    end_datetime: datetime
    reason: Optional[str] = None
    status: TimeOffStatus
    affected_appointments_count: int = 0
    reviewed_by_user_id: Optional[int] = None
    reviewed_at: Optional[datetime] = None
    rejection_reason: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class TimeOffApprovalRequest(BaseModel):
    status: TimeOffStatus = Field(..., description="APPROVED or REJECTED")
    rejection_reason: Optional[str] = Field(None, description="Reason if rejected")


class DoctorSchedulePeriodResponse(BaseModel):
    id: int
    day_of_week: int
    start_time: str
    end_time: str
    is_active: bool

    model_config = ConfigDict(from_attributes=True)


class DoctorScheduleResponse(BaseModel):
    working_periods: List[DoctorSchedulePeriodResponse] = []
    appointments: List[RandevuCevabi] = []
    approved_time_off: List[TimeOffRequestResponse] = []
    approved_time_offs: List[TimeOffRequestResponse] = []


class DoctorProfileResponse(BaseModel):
    id: int
    user_id: Optional[int] = None
    clinic_id: int
    first_name: str
    last_name: str
    specialty: str
    bio: Optional[str] = None
    image_url: Optional[str] = None
    email: str
    phone: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class DoctorProfileUpdateRequest(BaseModel):
    phone: Optional[str] = None
    bio: Optional[str] = None
    image_url: Optional[str] = None


class PatientQuickViewResponse(BaseModel):
    patient_id: int
    first_name: str
    last_name: str
    phone: str
    email: str
    recent_appointments: List[RandevuCevabi] = []
    clinical_notes: List[Any] = []
    treatment_plans: List[Any] = []
    procedures: List[Any] = []

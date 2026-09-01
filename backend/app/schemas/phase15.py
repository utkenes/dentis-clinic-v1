from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, ConfigDict
from app.models.appointment import AppointmentStatus
from app.schemas.treatment_room import TreatmentRoomResponse
from app.schemas.patient import PatientResponse
from app.schemas.doctor import DoktorCevabi
from app.schemas.service import HizmetCevabi


class PatientCheckInInput(BaseModel):
    arrival_note: Optional[str] = None


class RoomAssignmentInput(BaseModel):
    treatment_room_id: Optional[int] = None


class AppointmentStatusUpdateInput(BaseModel):
    status: AppointmentStatus
    note: Optional[str] = None


class OperationalAppointmentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    clinic_id: int
    patient_id: int
    doctor_id: int
    service_id: int
    treatment_room_id: Optional[int] = None
    start_datetime: datetime
    end_datetime: datetime
    status: AppointmentStatus
    notes: Optional[str] = None
    
    # Timestamps
    arrived_at: Optional[datetime] = None
    checked_in_by_user_id: Optional[int] = None
    arrival_note: Optional[str] = None
    waiting_started_at: Optional[datetime] = None
    treatment_started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    cancelled_at: Optional[datetime] = None
    cancellation_reason: Optional[str] = None
    no_show_at: Optional[datetime] = None
    no_show_note: Optional[str] = None

    # Nested Relations
    patient: Optional[PatientResponse] = None
    doctor: Optional[DoktorCevabi] = None
    service: Optional[HizmetCevabi] = None
    treatment_room: Optional[TreatmentRoomResponse] = None

    # Derived Operational Metadata
    arrival_duration_minutes: Optional[int] = None
    waiting_duration_minutes: Optional[int] = None
    is_late: bool = False
    late_minutes: int = 0
    has_medical_warning: bool = False
    medical_warning_summary: Optional[str] = None


class OperationsSummaryResponse(BaseModel):
    date: str
    total_today: int
    arrived_count: int
    waiting_count: int
    in_treatment_count: int
    completed_count: int
    no_show_count: int
    cancelled_count: int
    avg_waiting_time_minutes: float


class OperationsBoardResponse(BaseModel):
    summary: OperationsSummaryResponse
    upcoming: List[OperationalAppointmentResponse]
    arrived: List[OperationalAppointmentResponse]
    waiting: List[OperationalAppointmentResponse]
    in_treatment: List[OperationalAppointmentResponse]
    completed: List[OperationalAppointmentResponse]
    no_show: List[OperationalAppointmentResponse]
    cancelled: List[OperationalAppointmentResponse]


class DoctorTodayResponse(BaseModel):
    next_appointment: Optional[OperationalAppointmentResponse] = None
    waiting_patients: List[OperationalAppointmentResponse] = []
    in_treatment_patients: List[OperationalAppointmentResponse] = []
    completed_patients: List[OperationalAppointmentResponse] = []
    total_today_count: int = 0

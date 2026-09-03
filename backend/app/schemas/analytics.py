import enum
from datetime import datetime, date
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


class AnalyticsTimeWindow(str, enum.Enum):
    TODAY = "TODAY"
    LAST_7_DAYS = "LAST_7_DAYS"
    LAST_30_DAYS = "LAST_30_DAYS"
    THIS_MONTH = "THIS_MONTH"
    LAST_MONTH = "LAST_MONTH"
    THIS_QUARTER = "THIS_QUARTER"
    CUSTOM = "CUSTOM"


class AppointmentStatusBreakdown(BaseModel):
    pending: int = 0
    confirmed: int = 0
    arrived: int = 0
    waiting: int = 0
    in_treatment: int = 0
    completed: int = 0
    cancelled: int = 0
    no_show: int = 0


class WaitingRoomAnalytics(BaseModel):
    avg_waiting_time_minutes: float = 0.0
    avg_scheduled_start_delay_minutes: float = 0.0
    avg_treatment_duration_minutes: float = 0.0


class ClinicAnalyticsSummary(BaseModel):
    clinic_id: int
    time_window: AnalyticsTimeWindow
    start_date: str
    end_date: str
    total_appointments: int = 0
    completed_appointments: int = 0
    cancelled_appointments: int = 0
    no_show_appointments: int = 0
    completion_rate: float = 0.0
    cancellation_rate: float = 0.0
    no_show_rate: float = 0.0
    new_patients: int = 0
    active_patients: int = 0
    recalls_due: int = 0
    recalls_completed: int = 0
    recall_conversion_rate: float = 0.0
    lab_jobs_in_progress: int = 0
    avg_lab_turnaround_days: float = 0.0
    low_stock_items_count: int = 0
    expired_lots_count: int = 0
    sterilization_success_rate: float = 0.0
    waiting_room: WaitingRoomAnalytics


class DoctorWorkloadMetric(BaseModel):
    doctor_id: int
    doctor_name: str
    specialty: str
    total_appointments: int = 0
    completed_appointments: int = 0
    no_show_appointments: int = 0
    unique_patients: int = 0
    avg_waiting_delay_minutes: float = 0.0
    avg_treatment_duration_minutes: float = 0.0
    procedure_count: int = 0


class DoctorAnalyticsResponse(BaseModel):
    doctors: List[DoctorWorkloadMetric]


class RecallAnalyticsResponse(BaseModel):
    total_recalls: int = 0
    due_recalls: int = 0
    overdue_recalls: int = 0
    contacted_recalls: int = 0
    scheduled_recalls: int = 0
    completed_recalls: int = 0
    conversion_rate: float = 0.0


class LabAnalyticsResponse(BaseModel):
    jobs_created: int = 0
    jobs_delivered: int = 0
    jobs_overdue: int = 0
    jobs_requiring_rework: int = 0
    avg_turnaround_days: float = 0.0
    jobs_by_lab: Dict[str, int] = {}


class InventoryAnalyticsResponse(BaseModel):
    low_stock_count: int = 0
    out_of_stock_count: int = 0
    expired_lots_count: int = 0
    expiring_soon_lots_count: int = 0
    movement_count: int = 0
    most_used_materials: List[Dict[str, Any]] = []


class SterilizationAnalyticsResponse(BaseModel):
    cycles_completed: int = 0
    cycles_failed: int = 0
    success_rate: float = 0.0
    sets_sterilized: int = 0
    sets_currently_dirty: int = 0
    sets_awaiting_sterilization: int = 0
    avg_cycle_duration_minutes: float = 0.0

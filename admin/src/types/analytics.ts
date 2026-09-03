export enum AnalyticsTimeWindow {
  TODAY = 'TODAY',
  LAST_7_DAYS = 'LAST_7_DAYS',
  LAST_30_DAYS = 'LAST_30_DAYS',
  THIS_MONTH = 'THIS_MONTH',
  LAST_MONTH = 'LAST_MONTH',
  THIS_QUARTER = 'THIS_QUARTER',
  CUSTOM = 'CUSTOM',
}

export interface WaitingRoomAnalytics {
  avg_waiting_time_minutes: number;
  avg_scheduled_start_delay_minutes: number;
  avg_treatment_duration_minutes: number;
}

export interface ClinicAnalyticsSummary {
  clinic_id: number;
  time_window: AnalyticsTimeWindow;
  start_date: string;
  end_date: string;
  total_appointments: number;
  completed_appointments: number;
  cancelled_appointments: number;
  no_show_appointments: number;
  completion_rate: number;
  cancellation_rate: number;
  no_show_rate: number;
  new_patients: number;
  active_patients: number;
  recalls_due: number;
  recalls_completed: number;
  recall_conversion_rate: number;
  lab_jobs_in_progress: number;
  avg_lab_turnaround_days: number;
  low_stock_items_count: number;
  expired_lots_count: number;
  sterilization_success_rate: number;
  waiting_room: WaitingRoomAnalytics;
}

export interface DoctorWorkloadMetric {
  doctor_id: number;
  doctor_name: string;
  specialty: string;
  total_appointments: number;
  completed_appointments: number;
  no_show_appointments: number;
  unique_patients: number;
  avg_waiting_delay_minutes: number;
  avg_treatment_duration_minutes: number;
  procedure_count: number;
}

export interface DoctorAnalyticsResponse {
  doctors: DoctorWorkloadMetric[];
}

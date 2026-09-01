export interface TreatmentRoom {
  id: number;
  clinic_id: number;
  name: string;
  code?: string;
  room_type?: string;
  is_active: boolean;
  notes?: string;
  created_at: string;
  updated_at: string;
}

export interface TreatmentRoomCreateInput {
  name: string;
  code?: string;
  room_type?: string;
  notes?: string;
}

export interface TreatmentRoomUpdateInput {
  name?: string;
  code?: string;
  room_type?: string;
  is_active?: boolean;
  notes?: string;
}

export type OperationalAppointmentStatus =
  | 'PENDING'
  | 'CONFIRMED'
  | 'ARRIVED'
  | 'WAITING'
  | 'IN_TREATMENT'
  | 'COMPLETED'
  | 'NO_SHOW'
  | 'CANCELLED';

export interface OperationalAppointment {
  id: number;
  clinic_id: number;
  patient_id: number;
  doctor_id: number;
  service_id: number;
  treatment_room_id?: number;
  start_datetime: string;
  end_datetime: string;
  status: OperationalAppointmentStatus;
  notes?: string;

  // Operational Timestamps & Notes
  arrived_at?: string;
  checked_in_by_user_id?: number;
  arrival_note?: string;
  waiting_started_at?: string;
  treatment_started_at?: string;
  completed_at?: string;
  cancelled_at?: string;
  cancellation_reason?: string;
  no_show_at?: string;
  no_show_note?: string;

  // Relations
  patient?: {
    id: number;
    first_name: string;
    last_name: string;
    phone: string;
    email: string;
  };
  doctor?: {
    id: number;
    first_name: string;
    last_name: string;
    specialty: string;
  };
  service?: {
    id: number;
    name: string;
    duration_minutes: number;
  };
  treatment_room?: TreatmentRoom;

  // Derived Metadata
  arrival_duration_minutes?: number;
  waiting_duration_minutes?: number;
  is_late: boolean;
  late_minutes: number;
  has_medical_warning: boolean;
  medical_warning_summary?: string;
}

export interface OperationsSummary {
  date: string;
  total_today: number;
  arrived_count: number;
  waiting_count: number;
  in_treatment_count: number;
  completed_count: number;
  no_show_count: number;
  cancelled_count: number;
  avg_waiting_time_minutes: number;
}

export interface OperationsBoard {
  summary: OperationsSummary;
  upcoming: OperationalAppointment[];
  arrived: OperationalAppointment[];
  waiting: OperationalAppointment[];
  in_treatment: OperationalAppointment[];
  completed: OperationalAppointment[];
  no_show: OperationalAppointment[];
  cancelled: OperationalAppointment[];
}

export interface DoctorTodayResponse {
  next_appointment?: OperationalAppointment;
  waiting_patients: OperationalAppointment[];
  in_treatment_patients: OperationalAppointment[];
  completed_patients: OperationalAppointment[];
  total_today_count: number;
}

export interface PatientCheckInInput {
  arrival_note?: string;
}

export interface RoomAssignmentInput {
  treatment_room_id?: number | null;
}

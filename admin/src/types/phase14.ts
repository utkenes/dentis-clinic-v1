import { Doctor } from './index';

export enum PrescriptionStatus {
  DRAFT = 'DRAFT',
  ISSUED = 'ISSUED',
  CANCELLED = 'CANCELLED',
}

export enum LabJobType {
  CROWN = 'CROWN',
  BRIDGE = 'BRIDGE',
  IMPLANT_PROSTHESIS = 'IMPLANT_PROSTHESIS',
  DENTURE = 'DENTURE',
  NIGHT_GUARD = 'NIGHT_GUARD',
  ORTHODONTIC_ALIGNER = 'ORTHODONTIC_ALIGNER',
  VENEER = 'VENEER',
  OTHER = 'OTHER',
}

export enum LabJobStatus {
  DRAFT = 'DRAFT',
  READY_TO_SEND = 'READY_TO_SEND',
  SENT_TO_LAB = 'SENT_TO_LAB',
  IN_PROGRESS = 'IN_PROGRESS',
  RETURNED_TO_CLINIC = 'RETURNED_TO_CLINIC',
  QUALITY_CHECK = 'QUALITY_CHECK',
  REWORK_REQUIRED = 'REWORK_REQUIRED',
  READY_FOR_PATIENT = 'READY_FOR_PATIENT',
  DELIVERED = 'DELIVERED',
  CANCELLED = 'CANCELLED',
}

export enum RecallType {
  ROUTINE_CHECKUP = 'ROUTINE_CHECKUP',
  PERIODONTAL_MAINTENANCE = 'PERIODONTAL_MAINTENANCE',
  IMPLANT_CONTROL = 'IMPLANT_CONTROL',
  POST_EXTRACTION = 'POST_EXTRACTION',
  PROSTHESIS_CONTROL = 'PROSTHESIS_CONTROL',
  PEDODONTIC_CHECK = 'PEDODONTIC_CHECK',
  OTHER = 'OTHER',
}

export enum RecallStatus {
  OPEN = 'OPEN',
  CONTACTED = 'CONTACTED',
  SCHEDULED = 'SCHEDULED',
  COMPLETED = 'COMPLETED',
  CANCELLED = 'CANCELLED',
}

export enum TaskStatus {
  OPEN = 'OPEN',
  IN_PROGRESS = 'IN_PROGRESS',
  WAITING_DEPENDENCY = 'WAITING_DEPENDENCY',
  COMPLETED = 'COMPLETED',
  CANCELLED = 'CANCELLED',
}

export enum PriorityLevel {
  LOW = 'LOW',
  NORMAL = 'NORMAL',
  HIGH = 'HIGH',
  URGENT = 'URGENT',
}

// ----------------------------------------------------
// 1. Prescriptions
// ----------------------------------------------------

export interface PrescriptionItemInput {
  medication_name: string;
  dosage: string;
  route?: string;
  frequency: string;
  duration: string;
  instructions?: string;
  sort_order?: number;
}

export interface PrescriptionItemResponse {
  id: number;
  prescription_id: number;
  medication_name: string;
  dosage: string;
  route?: string | null;
  frequency: string;
  duration: string;
  instructions?: string | null;
  sort_order: number;
  created_at: string;
}

export interface PrescriptionCreateInput {
  appointment_id?: number | null;
  notes?: string | null;
  items: PrescriptionItemInput[];
}

export interface PrescriptionUpdateInput {
  notes?: string | null;
  items?: PrescriptionItemInput[] | null;
}

export interface PrescriptionResponse {
  id: number;
  clinic_id: number;
  patient_id: number;
  doctor_id: number;
  appointment_id?: number | null;
  created_by_user_id: number;
  status: PrescriptionStatus;
  notes?: string | null;
  issued_at?: string | null;
  created_at: string;
  updated_at: string;
  doctor?: Doctor | null;
  patient?: any | null;
  items: PrescriptionItemResponse[];
}

// ----------------------------------------------------
// 2. Care Instructions
// ----------------------------------------------------

export interface InstructionTemplateCreateInput {
  title: string;
  procedure_type?: string | null;
  content: string;
  is_active?: boolean;
}

export interface InstructionTemplateUpdateInput {
  title?: string | null;
  procedure_type?: string | null;
  content?: string | null;
  is_active?: boolean | null;
}

export interface InstructionTemplateResponse {
  id: number;
  clinic_id: number;
  title: string;
  procedure_type?: string | null;
  content: string;
  is_active: boolean;
  created_by_user_id: number;
  created_at: string;
  updated_at: string;
}

export interface PatientInstructionCreateInput {
  appointment_id?: number | null;
  procedure_id?: number | null;
  template_id?: number | null;
  title: string;
  content_snapshot: string;
}

export interface PatientInstructionResponse {
  id: number;
  clinic_id: number;
  patient_id: number;
  doctor_id: number;
  appointment_id?: number | null;
  procedure_id?: number | null;
  template_id?: number | null;
  title: string;
  content_snapshot: string;
  issued_at: string;
  created_by_user_id: number;
  created_at: string;
  doctor?: Doctor | null;
  patient?: any | null;
}

// ----------------------------------------------------
// 3. Dental Lab Workflow
// ----------------------------------------------------

export interface DentalLabCreateInput {
  name: string;
  contact_name?: string | null;
  phone?: string | null;
  email?: string | null;
  address?: string | null;
  notes?: string | null;
  is_active?: boolean;
}

export interface DentalLabUpdateInput {
  name?: string | null;
  contact_name?: string | null;
  phone?: string | null;
  email?: string | null;
  address?: string | null;
  notes?: string | null;
  is_active?: boolean | null;
}

export interface DentalLabResponse {
  id: number;
  clinic_id: number;
  name: string;
  contact_name?: string | null;
  phone?: string | null;
  email?: string | null;
  address?: string | null;
  notes?: string | null;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface LabJobCreateInput {
  patient_id: number;
  appointment_id?: number | null;
  treatment_plan_id?: number | null;
  procedure_id?: number | null;
  lab_id?: number | null;
  job_type: LabJobType;
  tooth_numbers?: string | null;
  material?: string | null;
  shade?: string | null;
  notes?: string | null;
  expected_return_date?: string | null;
}

export interface LabJobUpdateInput {
  lab_id?: number | null;
  job_type?: LabJobType | null;
  tooth_numbers?: string | null;
  material?: string | null;
  shade?: string | null;
  notes?: string | null;
  expected_return_date?: string | null;
}

export interface LabJobStatusUpdateInput {
  status: LabJobStatus;
  notes?: string | null;
}

export interface LabJobResponse {
  id: number;
  clinic_id: number;
  patient_id: number;
  doctor_id: number;
  appointment_id?: number | null;
  treatment_plan_id?: number | null;
  procedure_id?: number | null;
  lab_id?: number | null;
  job_type: LabJobType;
  status: LabJobStatus;
  is_overdue: boolean;
  patient_status_text: string;
  tooth_numbers?: string | null;
  material?: string | null;
  shade?: string | null;
  notes?: string | null;
  sent_at?: string | null;
  expected_return_date?: string | null;
  returned_at?: string | null;
  delivered_at?: string | null;
  created_by_user_id: number;
  created_at: string;
  updated_at: string;
  doctor?: Doctor | null;
  patient?: any | null;
  lab?: DentalLabResponse | null;
}

export interface LabJobMetricsResponse {
  total_count: number;
  pending_count: number;
  in_progress_count: number;
  returned_today_count: number;
  due_today_count: number;
  overdue_count: number;
  rework_count: number;
  ready_for_patient_count: number;
}

// ----------------------------------------------------
// 4. Recalls & Clinical Tasks
// ----------------------------------------------------

export interface RecallCreateInput {
  patient_id: number;
  doctor_id?: number | null;
  source_appointment_id?: number | null;
  source_procedure_id?: number | null;
  recall_type?: RecallType;
  due_date: string;
  priority?: PriorityLevel;
  notes?: string | null;
}

export interface RecallStatusUpdateInput {
  status: RecallStatus;
  appointment_id?: number | null;
  notes?: string | null;
}

export interface RecallResponse {
  id: number;
  clinic_id: number;
  patient_id: number;
  doctor_id?: number | null;
  source_appointment_id?: number | null;
  source_procedure_id?: number | null;
  appointment_id?: number | null;
  recall_type: RecallType;
  due_date: string;
  is_overdue: boolean;
  status: RecallStatus;
  priority: PriorityLevel;
  notes?: string | null;
  completed_at?: string | null;
  completed_by_user_id?: number | null;
  created_by_user_id: number;
  created_at: string;
  updated_at: string;
  doctor?: Doctor | null;
  patient?: any | null;
  created_by_user?: any | null;
}

export interface ClinicalTaskCreateInput {
  patient_id?: number | null;
  appointment_id?: number | null;
  doctor_id?: number | null;
  lab_job_id?: number | null;
  assigned_user_id?: number | null;
  title: string;
  description?: string | null;
  priority?: PriorityLevel;
  due_date?: string | null;
}

export interface ClinicalTaskStatusUpdateInput {
  status: TaskStatus;
  assigned_user_id?: number | null;
  description?: string | null;
}

export interface ClinicalTaskResponse {
  id: number;
  clinic_id: number;
  patient_id?: number | null;
  appointment_id?: number | null;
  doctor_id?: number | null;
  lab_job_id?: number | null;
  assigned_user_id?: number | null;
  title: string;
  description?: string | null;
  status: TaskStatus;
  priority: PriorityLevel;
  due_date?: string | null;
  is_overdue: boolean;
  completed_at?: string | null;
  created_by_user_id: number;
  created_at: string;
  updated_at: string;
  patient?: any | null;
  doctor?: Doctor | null;
  assigned_user?: any | null;
  created_by_user?: any | null;
}

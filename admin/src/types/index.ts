export enum UserRole {
  ADMIN = 'ADMIN',
  STAFF = 'STAFF',
  PATIENT = 'PATIENT',
  DOCTOR = 'DOCTOR',
}

export enum TimeOffStatus {
  PENDING = 'PENDING',
  APPROVED = 'APPROVED',
  REJECTED = 'REJECTED',
  CANCELLED = 'CANCELLED',
}

export enum AppointmentStatus {
  PENDING = 'PENDING',
  CONFIRMED = 'CONFIRMED',
  COMPLETED = 'COMPLETED',
  CANCELLED = 'CANCELLED',
  NO_SHOW = 'NO_SHOW',
}

export interface User {
  id: number;
  email: string;
  role: UserRole;
  clinic_id?: number | null;
  is_active: boolean;
  created_at: string;
  patient_profile?: Patient | null;
}


export interface RegisterRequest {
  first_name: string;
  last_name: string;
  email: string;
  password: string;
  clinic_code?: string | null;
  phone?: string | null;
}


export interface Clinic {
  id: number;
  name: string;
  slug: string;
  logo_url?: string | null;
  primary_color: string;
  phone?: string | null;
  email?: string | null;
  address?: string | null;
  is_active: boolean;
  created_at: string;
}

export interface Doctor {
  id: number;
  clinic_id: number;
  first_name: string;
  last_name: string;
  specialty: string;
  bio?: string | null;
  is_active: boolean;
  created_at: string;
  updated_at: string;
  services?: Service[];
}

export interface DoctorCreateInput {
  first_name: string;
  last_name: string;
  specialty: string;
  bio?: string;
  image_url?: string;
  service_ids?: number[];
  create_default_schedule?: boolean;
  create_login_account?: boolean;
  email?: string;
  password?: string;
}

export interface DoctorUpdateInput {
  first_name?: string;
  last_name?: string;
  specialty?: string;
  bio?: string;
  image_url?: string;
  is_active?: boolean;
  service_ids?: number[];
}


export interface Service {
  id: number;
  clinic_id: number;
  name: string;
  description?: string | null;
  duration_minutes: number;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface DoctorSchedule {
  id: number;
  clinic_id: number;
  doctor_id: number;
  day_of_week: number; // 0 = Pazartesi, 6 = Pazar
  start_time: string; // HH:MM:SS or HH:MM
  end_time: string; // HH:MM:SS or HH:MM
  is_active: boolean;
  created_at: string;
}

export interface DoctorTimeOff {
  id: number;
  clinic_id: number;
  doctor_id: number;
  start_datetime: string;
  end_datetime: string;
  reason?: string | null;
  created_at: string;
}

export interface Patient {
  id: number;
  clinic_id: number;
  user_id: number;
  first_name: string;
  last_name: string;
  phone: string;
  email: string;
  appointment_count: number;
  created_at: string;
}

export interface Appointment {
  id: number;
  clinic_id: number;
  patient_id: number;
  doctor_id: number;
  service_id: number;
  start_datetime: string;
  end_datetime: string;
  status: AppointmentStatus;
  notes?: string | null;
  cancelled_at?: string | null;
  created_at: string;
  updated_at: string;
  doctor?: Doctor;
  service?: Service;
  patient?: Patient;
}

export interface AuthTokenResponse {
  access_token: string;
  token_type: string;
}

export interface DoctorCreateInput {
  first_name: string;
  last_name: string;
  specialty: string;
  bio?: string;
}

export interface DoctorUpdateInput {
  first_name?: string;
  last_name?: string;
  specialty?: string;
  bio?: string;
  is_active?: boolean;
}

export interface ServiceCreateInput {
  name: string;
  description?: string;
  duration_minutes: number;
}

export interface ServiceUpdateInput {
  name?: string;
  description?: string;
  duration_minutes?: number;
  is_active?: boolean;
}

export interface ScheduleCreateInput {
  day_of_week: number;
  start_time: string;
  end_time: string;
}

export interface TimeOffCreateInput {
  start_datetime: string;
  end_datetime: string;
  reason?: string;
}

export interface TimeOffUpdateInput {
  start_datetime?: string;
  end_datetime?: string;
  reason?: string;
}

export interface ClinicUpdateInput {
  name?: string;
  logo_url?: string;
  primary_color?: string;
  phone?: string;
  email?: string;
  address?: string;
}

export interface AuditLog {
  id: number;
  clinic_id: number;
  actor_user_id?: number | null;
  actor_role: string;
  action: string;
  entity_type: string;
  entity_id: number;
  old_values?: Record<string, any> | null;
  new_values?: Record<string, any> | null;
  created_at: string;
}

export interface DashboardSummary {
  today_appointments_count: number;
  upcoming_appointments_count: number;
  active_doctors_count: number;
  active_services_count: number;
  today_feed: Appointment[];
}

export enum NotificationChannel {
  IN_APP = 'IN_APP',
  EMAIL = 'EMAIL',
  SMS = 'SMS',
}

export enum NotificationStatus {
  PENDING = 'PENDING',
  SENT = 'SENT',
  FAILED = 'FAILED',
  RETRYING = 'RETRYING',
}

export interface Notification {
  id: number;
  clinic_id: number;
  user_id: number;
  appointment_id?: number | null;
  title: string;
  body: string;
  event_key?: string | null;
  is_read: boolean;
  channel: NotificationChannel;
  status: NotificationStatus;
  recipient?: string | null;
  masked_recipient?: string | null;
  attempt_count: number;
  last_attempt_at?: string | null;
  sent_at?: string | null;
  failed_at?: string | null;
  failure_reason?: string | null;
  provider_message_id?: string | null;
  created_at: string;
}

export interface NotificationFilter {
  patient_id?: number;
  appointment_id?: number;
  channel?: NotificationChannel;
  status?: NotificationStatus;
  start_date?: string;
  end_date?: string;
  skip?: number;
  limit?: number;
}

export interface PatientPreference {
  id: number;
  patient_id: number;
  clinic_id: number;
  email_enabled: boolean;
  sms_enabled: boolean;
  in_app_enabled: boolean;
  appointment_reminders_enabled: boolean;
  created_at: string;
  updated_at: string;
}

export interface DoctorTimeOffRequest {
  id: number;
  clinic_id: number;
  doctor_id: number;
  doctor_name?: string | null;
  start_datetime: string;
  end_datetime: string;
  reason?: string | null;
  status: TimeOffStatus;
  affected_appointments_count: number;
  reviewed_by_user_id?: number | null;
  reviewed_at?: string | null;
  rejection_reason?: string | null;
  created_at?: string | null;
  updated_at?: string | null;
}

export interface DoctorDashboard {
  today_appointment_count: number;
  upcoming_appointment_count: number;
  completed_today_count: number;
  cancelled_today_count: number;
  no_show_count: number;
  next_appointment?: Appointment | null;
  pending_time_off_requests: DoctorTimeOffRequest[];
  upcoming_approved_time_off: DoctorTimeOffRequest[];
}

export interface DoctorProfile {
  id: number;
  user_id?: number | null;
  clinic_id: number;
  first_name: string;
  last_name: string;
  specialty: string;
  bio?: string | null;
  image_url?: string | null;
  email: string;
  phone?: string | null;
  services?: Service[];
}

export interface PatientQuickView {
  patient_id: number;
  first_name: string;
  last_name: string;
  phone: string;
  email: string;
  recent_appointments: Appointment[];
  clinical_notes: any[];
  treatment_plans: any[];
  procedures: any[];
}

// ==========================================
// PHASE 13 TYPES (INTAKE, DOCUMENTS, CONSENTS)
// ==========================================

export enum IntakeStatus {
  NOT_STARTED = 'NOT_STARTED',
  IN_PROGRESS = 'IN_PROGRESS',
  COMPLETED = 'COMPLETED',
  REVIEWED = 'REVIEWED',
}

export enum DocumentType {
  PANORAMIC_XRAY = 'PANORAMIC_XRAY',
  PERIAPICAL_XRAY = 'PERIAPICAL_XRAY',
  BITEWING_XRAY = 'BITEWING_XRAY',
  CBCT = 'CBCT',
  INTRAORAL_PHOTO = 'INTRAORAL_PHOTO',
  EXTRAORAL_PHOTO = 'EXTRAORAL_PHOTO',
  LAB_REPORT = 'LAB_REPORT',
  MEDICAL_REPORT = 'MEDICAL_REPORT',
  REFERRAL = 'REFERRAL',
  PRESCRIPTION_DOCUMENT = 'PRESCRIPTION_DOCUMENT',
  CONSENT_DOCUMENT = 'CONSENT_DOCUMENT',
  OTHER = 'OTHER',
}

export enum ConsentType {
  GENERAL_TREATMENT_CONSENT = 'GENERAL_TREATMENT_CONSENT',
  EXTRACTION_CONSENT = 'EXTRACTION_CONSENT',
  IMPLANT_CONSENT = 'IMPLANT_CONSENT',
  SURGERY_CONSENT = 'SURGERY_CONSENT',
  ROOT_CANAL_CONSENT = 'ROOT_CANAL_CONSENT',
  ORTHODONTIC_CONSENT = 'ORTHODONTIC_CONSENT',
  DATA_PRIVACY_CONSENT = 'DATA_PRIVACY_CONSENT',
  PHOTO_CONSENT = 'PHOTO_CONSENT',
  CUSTOM = 'CUSTOM',
}

export enum ConsentStatus {
  PENDING = 'PENDING',
  ACCEPTED = 'ACCEPTED',
  DECLINED = 'DECLINED',
  REVOKED = 'REVOKED',
}

export interface PatientIntake {
  id: number;
  clinic_id: number;
  patient_id: number;
  appointment_id: number;
  status: IntakeStatus;
  version: number;
  previous_version_id?: number | null;
  personal_info?: Record<string, any> | null;
  medical_history?: Record<string, any> | null;
  medications?: Record<string, any> | null;
  allergies?: Record<string, any> | null;
  special_conditions?: Record<string, any> | null;
  dental_complaint?: Record<string, any> | null;
  lifestyle?: Record<string, any> | null;
  submitted_at?: string | null;
  reviewed_at?: string | null;
  reviewed_by_doctor_id?: number | null;
  created_at: string;
  updated_at: string;
}

export interface IntakeWarnings {
  has_allergies: boolean;
  has_blood_thinners: boolean;
  has_diabetes: boolean;
  has_heart_disease: boolean;
  is_pregnant: boolean;
  warning_list: string[];
}

export interface ClinicalDocument {
  id: number;
  clinic_id: number;
  patient_id: number;
  appointment_id?: number | null;
  doctor_id?: number | null;
  uploaded_by_user_id: number;
  document_type: DocumentType;
  title: string;
  description?: string | null;
  file_name: string;
  storage_key: string;
  mime_type: string;
  file_size: number;
  checksum_sha256: string;
  document_date: string;
  patient_visible: boolean;
  tooth_number?: string | null;
  is_deleted: boolean;
  created_at: string;
  updated_at: string;
}

export interface ConsentTemplate {
  id: number;
  clinic_id: number;
  name: string;
  consent_type: ConsentType;
  content: string;
  version: number;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface PatientConsent {
  id: number;
  clinic_id: number;
  patient_id: number;
  appointment_id?: number | null;
  template_id: number;
  template_version: number;
  content_snapshot: string;
  status: ConsentStatus;
  accepted_at?: string | null;
  declined_at?: string | null;
  accepted_by_user_id?: number | null;
  patient_name_snapshot?: string | null;
  decision_metadata?: string | null;
  created_at: string;
  updated_at: string;
}

export interface TimelineEvent {
  id: string;
  event_type: 'APPOINTMENT' | 'INTAKE' | 'DOCUMENT' | 'PROCEDURE' | 'NOTE' | 'CONSENT' | 'CLINICAL_NOTE';
  title: string;
  description?: string | null;
  timestamp?: string | null;
  event_date?: string | null;
  metadata?: Record<string, any> | null;
}

export interface DoctorPatientListItem {
  id: number;
  first_name: string;
  last_name: string;
  phone: string;
  email?: string | null;
  date_of_birth?: string | null;
  last_appointment?: string | null;
  next_appointment?: string | null;
  latest_procedure?: string | null;
  has_intake_warning: boolean;
  intake_status: IntakeStatus;
  document_count: number;
}

export interface DoctorPatientListResponse {
  items: DoctorPatientListItem[];
  total: number;
  page: number;
  page_size: number;
}

export interface PatientOverview {
  id: number;
  clinic_id: number;
  first_name: string;
  last_name: string;
  phone: string;
  email?: string | null;
  date_of_birth?: string | null;
  allergies?: string | null;
  special_conditions?: string | null;
  medical_warnings: string[];
  medications?: string | null;
  latest_intake_status: IntakeStatus;
  next_appointment?: {
    id: number;
    start_datetime: string;
    service_id: number;
    status: string;
  } | null;
  active_treatment_plan_summary?: string | null;
  created_at: string;
}

export interface StaffListItem {
  id: number;
  clinic_id?: number | null;
  email: string;
  role: UserRole;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface StaffCreateInput {
  first_name: string;
  last_name: string;
  email: string;
  password: string;
}

export interface StaffUpdateInput {
  email?: string;
  is_active?: boolean;
}

export * from './clinical';
export * from './phase14';
export * from './inventory';
export * from './saas';
export * from './security';
export * from './analytics';
export * from './communication';




export enum CancellationReason {
  PATIENT_REQUEST = 'PATIENT_REQUEST',
  DOCTOR_UNAVAILABLE = 'DOCTOR_UNAVAILABLE',
  CLINIC_REQUEST = 'CLINIC_REQUEST',
  PAYMENT_ISSUE = 'PAYMENT_ISSUE',
  DUPLICATE = 'DUPLICATE',
  OTHER = 'OTHER',
}

export enum AttachmentCategory {
  XRAY = 'XRAY',
  PHOTO = 'PHOTO',
  REPORT = 'REPORT',
  CONSENT_FORM = 'CONSENT_FORM',
  LAB_DOCUMENT = 'LAB_DOCUMENT',
  OTHER = 'OTHER',
}

export interface PatientAttachment {
  id: number;
  clinic_id: number;
  patient_id: number;
  uploaded_by_user_id: number;
  category: AttachmentCategory;
  original_filename: string;
  storage_key: string;
  mime_type: string;
  size_bytes: number;
  notes?: string | null;
  created_at: string;
}

export interface PatientDuplicateMatch {
  match_reason: string;
  primary_patient: Patient;
  duplicate_patient: Patient;
}


export interface GlobalSearchResultItem {
  patient: Patient;
  last_appointment?: {
    id: number;
    start_datetime: string;
    end_datetime: string;
    status: string;
    doctor_name: string;
    service_name: string;
  } | null;
  next_appointment?: {
    id: number;
    start_datetime: string;
    end_datetime: string;
    status: string;
    doctor_name: string;
    service_name: string;
  } | null;
}

export interface GlobalSearchResponse {
  query: string;
  total: number;
  page: number;
  limit: number;
  items: GlobalSearchResultItem[];
}





export type FindingType =
  | 'healthy'
  | 'caries'
  | 'filling'
  | 'crown'
  | 'implant'
  | 'missing'
  | 'extraction_required'
  | 'root_canal'
  | 'bridge'
  | 'fracture'
  | 'periodontal_issue'
  | 'other';

export type ToothSurface =
  | 'mesial'
  | 'distal'
  | 'occlusal'
  | 'buccal'
  | 'lingual'
  | 'facial'
  | 'incisal';

export type TreatmentPlanStatus = 'DRAFT' | 'ACTIVE' | 'COMPLETED' | 'CANCELLED';

export type TreatmentPlanItemStatus = 'PLANNED' | 'APPROVED' | 'IN_PROGRESS' | 'COMPLETED' | 'CANCELLED';

export type ClinicalNoteType = 'GENERAL' | 'EXAMINATION' | 'DIAGNOSIS' | 'TREATMENT' | 'FOLLOW_UP';

export interface ClinicalRecord {
  id: number;
  clinic_id: number;
  patient_id: number;
  created_at: string;
  updated_at: string;
}

export interface ToothFinding {
  id: number;
  clinic_id: number;
  patient_id: number;
  clinical_record_id: number;
  tooth_number: number;
  finding_type: FindingType;
  surface?: ToothSurface | null;
  notes?: string | null;
  status: string;
  created_by_user_id: number;
  created_at: string;
  updated_at: string;
}

export interface ToothFindingCreate {
  tooth_number: number;
  finding_type: FindingType;
  surface?: ToothSurface | null;
  notes?: string | null;
}

export interface ToothFindingUpdate {
  finding_type?: FindingType;
  surface?: ToothSurface | null;
  notes?: string | null;
  status?: string;
}

export interface TreatmentPlanItem {
  id: number;
  clinic_id: number;
  treatment_plan_id: number;
  tooth_number?: number | null;
  service_id?: number | null;
  procedure_name: string;
  description?: string | null;
  status: TreatmentPlanItemStatus;
  estimated_cost?: number | null;
  sequence_order: number;
  created_at: string;
  updated_at: string;
}

export interface TreatmentPlanItemCreate {
  tooth_number?: number | null;
  service_id?: number | null;
  procedure_name: string;
  description?: string | null;
  estimated_cost?: number | null;
  sequence_order?: number;
}

export interface TreatmentPlanItemUpdate {
  tooth_number?: number | null;
  service_id?: number | null;
  procedure_name?: string;
  description?: string | null;
  status?: TreatmentPlanItemStatus;
  estimated_cost?: number | null;
  sequence_order?: number;
}

export interface TreatmentPlan {
  id: number;
  clinic_id: number;
  patient_id: number;
  clinical_record_id: number;
  title: string;
  description?: string | null;
  status: TreatmentPlanStatus;
  created_by_user_id: number;
  created_at: string;
  updated_at: string;
  items: TreatmentPlanItem[];
}

export interface TreatmentPlanCreate {
  title: string;
  description?: string | null;
  items?: TreatmentPlanItemCreate[];
}

export interface TreatmentPlanUpdate {
  title?: string;
  description?: string | null;
  status?: TreatmentPlanStatus;
}

export interface ClinicalProcedure {
  id: number;
  clinic_id: number;
  patient_id: number;
  clinical_record_id: number;
  treatment_plan_item_id?: number | null;
  appointment_id?: number | null;
  doctor_id?: number | null;
  tooth_number?: number | null;
  service_id?: number | null;
  procedure_name: string;
  notes?: string | null;
  performed_at: string;
  performed_by_user_id: number;
  created_at: string;
}

export interface ClinicalProcedureCreate {
  treatment_plan_item_id?: number | null;
  appointment_id?: number | null;
  doctor_id?: number | null;
  tooth_number?: number | null;
  service_id?: number | null;
  procedure_name: string;
  notes?: string | null;
  performed_at?: string | null;
}

export interface ClinicalNoteAmendment {
  id: number;
  clinic_id: number;
  clinical_note_id: number;
  content: string;
  reason: string;
  created_by_user_id: number;
  created_at: string;
}

export interface ClinicalNote {
  id: number;
  clinic_id: number;
  patient_id: number;
  clinical_record_id: number;
  author_user_id: number;
  note_type: ClinicalNoteType;
  content: string;
  is_finalized?: boolean;
  finalized_at?: string | null;
  finalized_by_user_id?: number | null;
  created_at: string;
  updated_at: string;
  amendments?: ClinicalNoteAmendment[];
}

export interface ClinicalNoteCreate {
  note_type: ClinicalNoteType;
  content: string;
}

export interface ClinicalNoteUpdate {
  note_type?: ClinicalNoteType;
  content?: string;
}


export interface ClinicalHistoryItem {
  id: string;
  type: 'procedure' | 'finding' | 'treatment_plan' | 'note';
  date: string;
  title: string;
  description?: string | null;
  tooth_number?: number | null;
  actor_name?: string | null;
  metadata?: Record<string, any> | null;
}

export interface ClinicalHistoryResponse {
  items: ClinicalHistoryItem[];
}

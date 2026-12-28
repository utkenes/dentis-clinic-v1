import { apiClient } from './axios';
import { ToothFinding } from '../../types/clinical';

export interface BoundingBoxNorm {
  x: number;
  y: number;
  w: number;
  h: number;
}

export interface DetectedDentalLesion {
  lesion_id: string;
  estimated_tooth_number: number;
  finding_type: 'caries' | 'filling' | 'root_canal' | 'extraction_required' | 'fracture';
  finding_label_tr: string;
  severity_code:
    | 'E1_E2_ENAMEL'
    | 'D1_SUPERFICIAL_DENTIN'
    | 'D2_D3_DEEP_PULPAL'
    | 'RESTORATION_PRESENT';
  severity_label_tr: string;
  estimated_surface: 'occlusal' | 'mesial' | 'distal' | 'buccal' | 'lingual';
  confidence: number;
  radiolucency_Drop_percent: number;
  icdas_score?: number;
  icdas_label_tr?: string;
  pulp_proximity_percent?: number;
  recommended_procedure: string;
  clinical_note_suggestion: string;
  bbox: BoundingBoxNorm;
}

export interface ImageQualityMetrics {
  width: number;
  height: number;
  modality: 'xray_radiograph' | 'intraoral_photo';
  modality_label_tr: string;
  raw_contrast_std: number;
  clahe_contrast_std: number;
  contrast_gain_percent: number;
  enamel_coverage_percent: number;
  segmented_crown_count?: number;
}

export interface CariesAnalysisResponse {
  analysis_id: string;
  pipeline_version: string;
  processing_time_ms: number;
  quality_metrics: ImageQualityMetrics;
  lesion_count: number;
  caries_count: number;
  overall_risk_level: 'LOW' | 'MODERATE' | 'HIGH';
  summary_tr: string;
  detections: DetectedDentalLesion[];
  clahe_image_data_url: string;
  heatmap_image_data_url: string;
  segmentation_image_data_url?: string;
  annotated_image_data_url: string;
}

export interface BenchmarkCaseMetric {
  case_id: string;
  title: string;
  modality: string;
  ground_truth_count: number;
  detected_count: number;
  true_positives: number;
  false_positives: number;
  false_negatives: number;
  mean_iou_percent: number;
  processing_time_ms: number;
}

export interface CariesBenchmarkReport {
  pipeline_version: string;
  iou_match_threshold: number;
  total_cases: number;
  total_ground_truth_lesions: number;
  true_positives: number;
  false_positives: number;
  false_negatives: number;
  precision_percent: number;
  recall_percent: number;
  f1_score_percent: number;
  mean_iou_percent: number;
  average_latency_ms: number;
  cases: BenchmarkCaseMetric[];
}

export interface SampleRadiographPreset {
  preset_id: string;
  title: string;
  description: string;
  modality: string;
  expected_focus_teeth: number[];
}

export interface PresetAnalysisResponse {
  preset_id: string;
  raw_image_data_url: string;
  analysis: CariesAnalysisResponse;
}

export interface ApplyDetectionPayload {
  tooth_number: number;
  finding_type: string;
  surface?: string;
  severity_code?: string;
  confidence?: number;
  severity_label_tr?: string;
  recommended_procedure?: string;
  notes?: string;
}

export interface GenerateAiTreatmentPlanPayload {
  plan_title?: string;
  sync_odontogram_findings?: boolean;
  detections: ApplyDetectionPayload[];
}

export interface ScheduledPlanStepSummary {
  sequence_order: number;
  tooth_number: number;
  clinical_phase_tr: string;
  procedure_name: string;
  priority_score: number;
  estimated_cost: number;
  matched_service_id?: number | null;
}

export interface GenerateAiTreatmentPlanResponse {
  treatment_plan_id: number;
  plan_title: string;
  status: string;
  created_findings_count: number;
  scheduled_items_count: number;
  total_estimated_cost: number;
  scheduling_rationale_tr: string;
  steps: ScheduledPlanStepSummary[];
}

export interface AiTriageLogResponse {
  id: number;
  clinic_id: number;
  patient_id: number;
  patient_full_name?: string | null;
  patient_phone?: string | null;
  mode: 'PRE_VISIT' | 'POST_VISIT';
  patient_message: string;
  pain_scale?: number | null;
  urgency_score: number;
  triage_level: string;
  triage_badge_tr: string;
  recommended_department: string;
  assistant_reply_tr: string;
  red_flag_alerts: string[];
  probable_conditions: string[];
  attached_caries_count?: number | null;
  is_reviewed_by_doctor: boolean;
  created_at: string;
}

export interface AiRadiologyScanLogResponse {
  id: number;
  clinic_id: number;
  patient_id: number;
  analysis_id: string;
  source_label: string;
  modality: string;
  pipeline_version: string;
  segmented_crown_count: number;
  lesion_count: number;
  caries_count: number;
  max_icdas_score: number;
  max_pulp_proximity: number;
  overall_risk_level: string;
  summary_tr: string;
  detected_teeth: number[];
  progression_note_tr?: string | null;
  created_at: string;
}

export interface PatientClinicalContextSummary {
  patient_id: number;
  full_name: string;
  active_findings_count: number;
  active_caries_teeth: number[];
  recent_procedures: string[];
  active_medications: string[];
  known_allergies?: string | null;
  medical_alerts: string[];
  upcoming_appointment_date?: string | null;
  last_procedure_date?: string | null;
}

export interface ProbableConditionItem {
  condition_name: string;
  probability_percent: number;
  rationale: string;
}

export interface ClinicalAssistantRequest {
  mode: 'PRE_VISIT' | 'POST_VISIT';
  message: string;
  selected_symptoms?: string[];
  pain_scale?: number;
  symptom_duration_days?: number;
  attached_caries_count?: number;
  attached_highest_severity?: string;
}

export interface ClinicalAssistantResponse {
  mode: 'PRE_VISIT' | 'POST_VISIT';
  urgency_score: number;
  triage_level: 'ROUTINE' | 'PRIORITY_48H' | 'URGENT_SAME_DAY' | 'EMERGENCY_IMMEDIATE';
  triage_badge_tr: string;
  recommended_department: string;
  assistant_reply_tr: string;
  action_checklist: string[];
  red_flag_alerts: string[];
  probable_conditions: ProbableConditionItem[];
  patient_context: PatientClinicalContextSummary;
}

export interface MedicationSafetyAlert {
  medication_name: string;
  severity: 'CRITICAL' | 'HIGH' | 'MODERATE';
  interaction_type: string;
  reason_tr: string;
  safe_alternative_tr: string;
}

export interface PrescriptionSafetyCheckResponse {
  patient_id: number;
  overall_safety_status: 'SAFE' | 'CAUTION' | 'CRITICAL_CONTRAINDICATION';
  patient_allergies_summary: string;
  patient_conditions_summary: string;
  active_prescriptions_checked: string[];
  alerts: MedicationSafetyAlert[];
  summary_tr: string;
}

export const aiClinicalApi = {
  getRadiologyPresets: async (): Promise<SampleRadiographPreset[]> => {
    const res = await apiClient.get<SampleRadiographPreset[]>('/ai/radiology/presets');
    return res.data;
  },

  getRadiologyBenchmark: async (iouThreshold = 0.35): Promise<CariesBenchmarkReport> => {
    const res = await apiClient.get<CariesBenchmarkReport>(
      `/ai/radiology/benchmark?iou_threshold=${iouThreshold}`
    );
    return res.data;
  },

  analyzePresetRadiograph: async (
    presetId: string,
    sensitivity = 0.5,
    patientId?: number
  ): Promise<PresetAnalysisResponse> => {
    const pParam = patientId ? `&patient_id=${patientId}` : '';
    const res = await apiClient.post<PresetAnalysisResponse>(
      `/ai/radiology/analyze-preset/${presetId}?sensitivity=${sensitivity}${pParam}`
    );
    return res.data;
  },

  analyzeUploadedDentalImage: async (
    file: File,
    options?: { hintToothNumber?: number; sensitivity?: number; patientId?: number }
  ): Promise<CariesAnalysisResponse> => {
    const formData = new FormData();
    formData.append('file', file);
    if (options?.hintToothNumber) {
      formData.append('hint_tooth_number', String(options.hintToothNumber));
    }
    if (options?.patientId) {
      formData.append('patient_id', String(options.patientId));
    }
    formData.append('sensitivity', String(options?.sensitivity ?? 0.5));

    const res = await apiClient.post<CariesAnalysisResponse>('/ai/radiology/analyze', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
    return res.data;
  },

  getRadiologyScanHistory: async (patientId?: number): Promise<AiRadiologyScanLogResponse[]> => {
    const query = patientId ? `?patient_id=${patientId}` : '';
    const res = await apiClient.get<AiRadiologyScanLogResponse[]>(`/ai/radiology/scans${query}`);
    return res.data;
  },

  applyDetectionToOdontogram: async (
    patientId: number,
    payload: ApplyDetectionPayload
  ): Promise<ToothFinding> => {
    const res = await apiClient.post<ToothFinding>(
      `/ai/patients/${patientId}/apply-finding`,
      payload
    );
    return res.data;
  },

  generateAiTreatmentPlan: async (
    patientId: number,
    payload: GenerateAiTreatmentPlanPayload
  ): Promise<GenerateAiTreatmentPlanResponse> => {
    const res = await apiClient.post<GenerateAiTreatmentPlanResponse>(
      `/ai/patients/${patientId}/generate-treatment-plan`,
      payload
    );
    return res.data;
  },

  getPatientTriageLogs: async (patientId: number): Promise<AiTriageLogResponse[]> => {
    const res = await apiClient.get<AiTriageLogResponse[]>(`/ai/patients/${patientId}/triage-logs`);
    return res.data;
  },

  markTriageLogReviewed: async (logId: number): Promise<AiTriageLogResponse> => {
    const res = await apiClient.patch<AiTriageLogResponse>(`/ai/triage-logs/${logId}/review`);
    return res.data;
  },

  getClinicTriageQueue: async (
    onlyUnreviewed = true,
    minUrgency = 0
  ): Promise<AiTriageLogResponse[]> => {
    const res = await apiClient.get<AiTriageLogResponse[]>(
      `/ai/triage-queue?only_unreviewed=${onlyUnreviewed}&min_urgency=${minUrgency}`
    );
    return res.data;
  },

  getPatientClinicalContext: async (patientId?: number): Promise<PatientClinicalContextSummary> => {
    const query = patientId ? `?patient_id=${patientId}` : '';
    const res = await apiClient.get<PatientClinicalContextSummary>(
      `/ai/patient/clinical-context${query}`
    );
    return res.data;
  },

  askClinicalAssistant: async (
    payload: ClinicalAssistantRequest,
    patientId?: number
  ): Promise<ClinicalAssistantResponse> => {
    const query = patientId ? `?patient_id=${patientId}` : '';
    const res = await apiClient.post<ClinicalAssistantResponse>(
      `/ai/patient/assistant${query}`,
      payload
    );
    return res.data;
  },

  checkPrescriptionSafety: async (
    patientId: number,
    medications: string[]
  ): Promise<PrescriptionSafetyCheckResponse> => {
    const res = await apiClient.post<PrescriptionSafetyCheckResponse>(
      `/ai/patients/${patientId}/prescription-check`,
      { medications }
    );
    return res.data;
  },
};

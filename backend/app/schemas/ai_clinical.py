"""
AI Radyoloji / Diş Çürük Tespiti ve Hasta Profili Duyarlı Klinik Triyaj Asistanı Şemaları.
"""

from typing import List, Optional, Literal
from pydantic import BaseModel, Field


class BoundingBoxNorm(BaseModel):
    x: float = Field(..., ge=0.0, le=1.0, description="Normalize sol üst X (0..1)")
    y: float = Field(..., ge=0.0, le=1.0, description="Normalize sol üst Y (0..1)")
    w: float = Field(..., ge=0.0, le=1.0, description="Normalize genişlik (0..1)")
    h: float = Field(..., ge=0.0, le=1.0, description="Normalize yükseklik (0..1)")


class DetectedDentalLesion(BaseModel):
    lesion_id: str
    estimated_tooth_number: int = Field(..., ge=11, le=85, description="Tahmini FDI diş numarası")
    finding_type: Literal["caries", "filling", "root_canal", "extraction_required", "fracture"]
    finding_label_tr: str
    severity_code: Literal[
        "E1_E2_ENAMEL",
        "D1_SUPERFICIAL_DENTIN",
        "D2_D3_DEEP_PULPAL",
        "RESTORATION_PRESENT",
    ]
    severity_label_tr: str
    estimated_surface: Literal["occlusal", "mesial", "distal", "buccal", "lingual"]
    confidence: float = Field(..., ge=0.0, le=1.0)
    radiolucency_Drop_percent: float = Field(..., ge=0.0, le=100.0)
    icdas_score: int = Field(default=0, ge=0, le=6, description="ICDAS II klinik evre (0-6)")
    icdas_label_tr: str = Field(default="ICDAS 0", description="ICDAS II Türkçe klinik açıklama")
    pulp_proximity_percent: float = Field(
        default=0.0,
        ge=0.0,
        le=100.0,
        description="Lezyonun pulpa odasına tahmini anatomik yakınlık yüzdesi (0..100)",
    )
    recommended_procedure: str
    clinical_note_suggestion: str
    bbox: BoundingBoxNorm


class ImageQualityMetrics(BaseModel):
    width: int
    height: int
    modality: Literal["xray_radiograph", "intraoral_photo"]
    modality_label_tr: str
    raw_contrast_std: float
    clahe_contrast_std: float
    contrast_gain_percent: float
    enamel_coverage_percent: float
    segmented_crown_count: int = Field(
        default=0,
        ge=0,
        description="Watershed algoritmasıyla ayrıştırılan bağımsız diş kuronu sayısı",
    )


class CariesAnalysisResponse(BaseModel):
    analysis_id: str
    pipeline_version: str
    processing_time_ms: float
    quality_metrics: ImageQualityMetrics
    lesion_count: int
    caries_count: int
    overall_risk_level: Literal["LOW", "MODERATE", "HIGH"]
    summary_tr: str
    detections: List[DetectedDentalLesion]
    clahe_image_data_url: str
    heatmap_image_data_url: str
    segmentation_image_data_url: str = Field(
        default="",
        description="Watershed diş kuronu sınırları ve pulpa yakınlık vektör haritası",
    )
    annotated_image_data_url: str


class BenchmarkCaseMetric(BaseModel):
    case_id: str
    title: str
    modality: str
    ground_truth_count: int
    detected_count: int
    true_positives: int
    false_positives: int
    false_negatives: int
    mean_iou_percent: float
    processing_time_ms: float


class CariesBenchmarkReport(BaseModel):
    pipeline_version: str
    iou_match_threshold: float
    total_cases: int
    total_ground_truth_lesions: int
    true_positives: int
    false_positives: int
    false_negatives: int
    precision_percent: float
    recall_percent: float
    f1_score_percent: float
    mean_iou_percent: float
    average_latency_ms: float
    cases: List[BenchmarkCaseMetric]


class SampleRadiographPreset(BaseModel):
    preset_id: str
    title: str
    description: str
    modality: str
    expected_focus_teeth: List[int]


class ApplyDetectionToOdontogramRequest(BaseModel):
    tooth_number: int = Field(..., ge=11, le=85)
    finding_type: str = Field(default="caries")
    surface: Optional[str] = Field(default="occlusal")
    severity_code: Optional[str] = Field(default=None)
    confidence: Optional[float] = Field(default=None)
    severity_label_tr: Optional[str] = Field(default=None)
    recommended_procedure: Optional[str] = Field(default=None)
    notes: Optional[str] = Field(default=None)


class GenerateAiTreatmentPlanRequest(BaseModel):
    plan_title: Optional[str] = Field(
        default=None,
        max_length=255,
        description="Özel tedavi planı başlığı (boş bırakılırsa otomatik üretilir)",
    )
    sync_odontogram_findings: bool = Field(
        default=True,
        description="Tedavi planı üretilirken eksik çürük bulgularını Odontogram'a otomatik işle",
    )
    detections: List[ApplyDetectionToOdontogramRequest] = Field(..., min_length=1)


class ScheduledPlanStepSummary(BaseModel):
    sequence_order: int
    tooth_number: int
    clinical_phase_tr: str
    procedure_name: str
    priority_score: float
    estimated_cost: float
    matched_service_id: Optional[int] = None


class GenerateAiTreatmentPlanResponse(BaseModel):
    treatment_plan_id: int
    plan_title: str
    status: str
    created_findings_count: int
    scheduled_items_count: int
    total_estimated_cost: float
    scheduling_rationale_tr: str
    steps: List[ScheduledPlanStepSummary]


class AiTriageLogResponse(BaseModel):
    id: int
    clinic_id: int
    patient_id: int
    patient_full_name: Optional[str] = None
    patient_phone: Optional[str] = None
    mode: str
    patient_message: str
    pain_scale: Optional[int] = None
    urgency_score: int
    triage_level: str
    triage_badge_tr: str
    recommended_department: str
    assistant_reply_tr: str
    red_flag_alerts: List[str]
    probable_conditions: List[str]
    attached_caries_count: Optional[int] = None
    is_reviewed_by_doctor: bool
    created_at: str


class AiRadiologyScanLogResponse(BaseModel):
    id: int
    clinic_id: int
    patient_id: int
    analysis_id: str
    source_label: str
    modality: str
    pipeline_version: str
    segmented_crown_count: int
    lesion_count: int
    caries_count: int
    max_icdas_score: int
    max_pulp_proximity: float
    overall_risk_level: str
    summary_tr: str
    detected_teeth: List[int]
    progression_note_tr: Optional[str] = None
    created_at: str


class ClinicalAssistantMessageRequest(BaseModel):
    mode: Literal["PRE_VISIT", "POST_VISIT"] = Field(
        default="PRE_VISIT",
        description="Muayene öncesi triyaj veya muayene sonrası bakım modu",
    )
    message: str = Field(..., min_length=2, max_length=2000)
    selected_symptoms: List[str] = Field(default_factory=list)
    pain_scale: Optional[int] = Field(default=None, ge=0, le=10)
    symptom_duration_days: Optional[int] = Field(default=None, ge=0, le=365)
    attached_caries_count: Optional[int] = Field(default=None, ge=0)
    attached_highest_severity: Optional[str] = Field(default=None)


class PatientClinicalContextSummary(BaseModel):
    patient_id: int
    full_name: str
    active_findings_count: int
    active_caries_teeth: List[int]
    recent_procedures: List[str]
    active_medications: List[str]
    known_allergies: Optional[str] = None
    medical_alerts: List[str]
    upcoming_appointment_date: Optional[str] = None
    last_procedure_date: Optional[str] = None


class ProbableConditionItem(BaseModel):
    condition_name: str
    probability_percent: int
    rationale: str


class ClinicalAssistantResponse(BaseModel):
    mode: Literal["PRE_VISIT", "POST_VISIT"]
    urgency_score: int = Field(..., ge=0, le=100)
    triage_level: Literal["ROUTINE", "PRIORITY_48H", "URGENT_SAME_DAY", "EMERGENCY_IMMEDIATE"]
    triage_badge_tr: str
    recommended_department: str
    assistant_reply_tr: str
    action_checklist: List[str]
    red_flag_alerts: List[str]
    probable_conditions: List[ProbableConditionItem]
    patient_context: PatientClinicalContextSummary


class PrescriptionSafetyCheckRequest(BaseModel):
    medications: List[str] = Field(..., min_length=1, description="Denetlenecek ilaç adları listesi")


class MedicationSafetyAlert(BaseModel):
    medication_name: str
    severity: Literal["CRITICAL", "HIGH", "MODERATE"]
    interaction_type: str
    reason_tr: str
    safe_alternative_tr: str


class PrescriptionSafetyCheckResponse(BaseModel):
    patient_id: int
    overall_safety_status: Literal["SAFE", "CAUTION", "CRITICAL_CONTRAINDICATION"]
    patient_allergies_summary: str
    patient_conditions_summary: str
    active_prescriptions_checked: List[str]
    alerts: List[MedicationSafetyAlert]
    summary_tr: str

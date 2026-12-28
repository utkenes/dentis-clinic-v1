import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { BrowserRouter } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { AiRadiologyCariesPanel } from '../features/clinical-ai/AiRadiologyCariesPanel';
import { DoctorPatientTriageHistoryCard } from '../features/clinical-ai/DoctorPatientTriageHistoryCard';
import { PatientAiAssistantPage } from '../pages/patient/PatientAiAssistantPage';
import { aiClinicalApi } from '../lib/api/aiClinicalApi';

vi.mock('../lib/api/aiClinicalApi', () => ({
  aiClinicalApi: {
    getRadiologyPresets: vi.fn(),
    getRadiologyBenchmark: vi.fn(),
    getRadiologyScanHistory: vi.fn().mockResolvedValue([]),
    analyzePresetRadiograph: vi.fn(),
    analyzeUploadedDentalImage: vi.fn(),
    applyDetectionToOdontogram: vi.fn(),
    generateAiTreatmentPlan: vi.fn(),
    getPatientTriageLogs: vi.fn(),
    getClinicTriageQueue: vi.fn().mockResolvedValue([]),
    markTriageLogReviewed: vi.fn(),
    getPatientClinicalContext: vi.fn(),
    askClinicalAssistant: vi.fn(),
    checkPrescriptionSafety: vi.fn(),
  },
}));

describe('Phase 20: AI Dental Caries Radiology & Profile-Aware Clinical Assistant Suite', () => {
  let queryClient: QueryClient;

  beforeEach(() => {
    vi.clearAllMocks();
    queryClient = new QueryClient({
      defaultOptions: { queries: { retry: false, gcTime: 0 } },
    });
  });

  it('analyzes a sample dental radiograph and applies detected caries to Odontogram', async () => {
    vi.mocked(aiClinicalApi.getRadiologyPresets).mockResolvedValue([
      {
        preset_id: 'bitewing_molar_caries',
        title: 'Bitewing Azı Çürüğü — Sağ Arka',
        description: 'Test preset',
        modality: 'xray_radiograph',
        expected_focus_teeth: [16],
      },
    ]);

    vi.mocked(aiClinicalApi.analyzePresetRadiograph).mockResolvedValue({
      preset_id: 'bitewing_molar_caries',
      raw_image_data_url: 'data:image/png;base64,iVBORw0KGgo=',
      analysis: {
        analysis_id: 'test-123',
        pipeline_version: 'CLAHE-BlackHat-NMS-v2.0',
        processing_time_ms: 18.4,
        quality_metrics: {
          width: 720,
          height: 420,
          modality: 'xray_radiograph',
          modality_label_tr: 'Dental Röntgen',
          raw_contrast_std: 48.2,
          clahe_contrast_std: 63.1,
          contrast_gain_percent: 30.9,
          enamel_coverage_percent: 34.5,
        },
        lesion_count: 1,
        caries_count: 1,
        overall_risk_level: 'HIGH',
        summary_tr: 'Görüntü üzerinde 1 adet olası çürük odağı (#36) tespit edildi.',
        detections: [
          {
            lesion_id: 'lesion-1',
            estimated_tooth_number: 36,
            finding_type: 'caries',
            finding_label_tr: 'Derin Diş Çürüğü',
            severity_code: 'D2_D3_DEEP_PULPAL',
            severity_label_tr: 'Derin Dentin Çürüğü / Pulpa Riski (D2-D3)',
            estimated_surface: 'occlusal',
            confidence: 0.92,
            radiolucency_Drop_percent: 56.4,
            recommended_procedure: 'Kanal Tedavisi (Endodonti)',
            clinical_note_suggestion: 'AI Tespiti #36',
            bbox: { x: 0.4, y: 0.5, w: 0.1, h: 0.1 },
          },
        ],
        clahe_image_data_url: 'data:image/png;base64,iVBORw0KGgo=',
        heatmap_image_data_url: 'data:image/png;base64,iVBORw0KGgo=',
        annotated_image_data_url: 'data:image/png;base64,iVBORw0KGgo=',
      },
    });

    vi.mocked(aiClinicalApi.applyDetectionToOdontogram).mockResolvedValue({
      id: 99,
      clinic_id: 1,
      patient_id: 7,
      clinical_record_id: 10,
      tooth_number: 36,
      finding_type: 'caries',
      surface: 'occlusal',
      notes: 'AI Tespiti #36',
      status: 'ACTIVE',
      created_by_user_id: 2,
      created_at: '2026-12-25T10:00:00Z',
      updated_at: '2026-12-25T10:00:00Z',
    });

    render(
      <QueryClientProvider client={queryClient}>
        <AiRadiologyCariesPanel patientId={7} allowApplyToOdontogram={true} />
      </QueryClientProvider>
    );

    const presetBtn = await screen.findByRole('button', { name: /Bitewing Azı Çürüğü/i });
    fireEvent.click(presetBtn);

    expect(await screen.findByText(/Derin Diş Çürüğü/i)).toBeInTheDocument();
    expect(screen.getByText(/%92 Güven/i)).toBeInTheDocument();

    const applyBtn = screen.getByRole('button', { name: /Odontogram'a İşle/i });
    fireEvent.click(applyBtn);

    await waitFor(() => {
      expect(aiClinicalApi.applyDetectionToOdontogram).toHaveBeenCalledWith(
        7,
        expect.objectContaining({ tooth_number: 36, finding_type: 'caries' })
      );
    });
    expect(await screen.findByText(/Odontogram'a İşlendi/i)).toBeInTheDocument();
  });

  it('renders Patient AI Assistant with live patient profile memory and triage response', async () => {
    vi.mocked(aiClinicalApi.getPatientClinicalContext).mockResolvedValue({
      patient_id: 7,
      full_name: 'Ali Can',
      active_findings_count: 1,
      active_caries_teeth: [16],
      recent_procedures: ['Diş #48: Cerrahi Çekim'],
      active_medications: ['Amoksisilin (1000mg, 2x1)'],
      known_allergies: 'Penisilin Alerjisi',
      medical_alerts: ['Alerji Kaydı: Penisilin Alerjisi'],
      upcoming_appointment_date: '28.12.2026 14:00',
      last_procedure_date: '24.12.2026',
    });

    vi.mocked(aiClinicalApi.askClinicalAssistant).mockResolvedValue({
      mode: 'PRE_VISIT',
      urgency_score: 84,
      triage_level: 'EMERGENCY_IMMEDIATE',
      triage_badge_tr: '🔴 ACİL KLİNİK MÜDAHALE (Aynı Gün)',
      recommended_department: 'Endodonti (Kanal Tedavisi)',
      assistant_reply_tr: 'Merhaba Ali Can, acil endodonti muayenesi önerilir.',
      action_checklist: ['Önerilen Klinik Branş: Endodonti'],
      red_flag_alerts: ['Penisilin alerji kaydınız bulunuyor.'],
      probable_conditions: [
        {
          condition_name: 'Semptomatik İrreversible Pulpitis',
          probability_percent: 88,
          rationale: 'Gece zonklayan ağrı semptomu.',
        },
      ],
      patient_context: {
        patient_id: 7,
        full_name: 'Ali Can',
        active_findings_count: 1,
        active_caries_teeth: [16],
        recent_procedures: ['Diş #48: Cerrahi Çekim'],
        active_medications: ['Amoksisilin (1000mg, 2x1)'],
        known_allergies: 'Penisilin Alerjisi',
        medical_alerts: [],
      },
    });

    render(
      <QueryClientProvider client={queryClient}>
        <BrowserRouter>
          <PatientAiAssistantPage />
        </BrowserRouter>
      </QueryClientProvider>
    );

    expect(await screen.findByText(/Merhaba, Ali Can/i)).toBeInTheDocument();
    expect(screen.getByText(/Diş #16/i)).toBeInTheDocument();
    expect(screen.getByText(/Penisilin Alerjisi/i)).toBeInTheDocument();

    const nightPainChip = screen.getByRole('button', { name: /Gece uyandıran zonklama/i });
    fireEvent.click(nightPainChip);

    const submitBtn = screen.getByRole('button', { name: /Değerlendir/i });
    fireEvent.click(submitBtn);

    expect(await screen.findByText(/Skor: 84\/100/i)).toBeInTheDocument();
    expect(screen.getByText(/Semptomatik İrreversible Pulpitis/i)).toBeInTheDocument();
  });

  it('synthesizes a priority-scheduled AI treatment plan and reviews patient triage logs', async () => {
    vi.mocked(aiClinicalApi.getRadiologyPresets).mockResolvedValue([
      {
        preset_id: 'bitewing_molar_caries',
        title: 'Bitewing Azı Çürüğü — Sağ Arka',
        description: 'Test preset',
        modality: 'xray_radiograph',
        expected_focus_teeth: [36],
      },
    ]);
    vi.mocked(aiClinicalApi.analyzePresetRadiograph).mockResolvedValue({
      preset_id: 'bitewing_molar_caries',
      raw_image_data_url: 'data:image/png;base64,iVBORw0KGgo=',
      analysis: {
        analysis_id: 'test-plan-1',
        pipeline_version: 'CLAHE-BlackHat-NMS-v2.0',
        processing_time_ms: 14.2,
        quality_metrics: {
          width: 720,
          height: 420,
          modality: 'xray_radiograph',
          modality_label_tr: 'Dental Röntgen',
          raw_contrast_std: 45,
          clahe_contrast_std: 61,
          contrast_gain_percent: 35.5,
          enamel_coverage_percent: 33.0,
        },
        lesion_count: 1,
        caries_count: 1,
        overall_risk_level: 'HIGH',
        summary_tr: '1 derin çürük saptandı.',
        detections: [
          {
            lesion_id: 'lesion-1',
            estimated_tooth_number: 36,
            finding_type: 'caries',
            finding_label_tr: 'Derin Diş Çürüğü',
            severity_code: 'D2_D3_DEEP_PULPAL',
            severity_label_tr: 'Derin Dentin Çürüğü (D2-D3)',
            estimated_surface: 'occlusal',
            confidence: 0.93,
            radiolucency_Drop_percent: 58,
            recommended_procedure: 'Kanal Tedavisi',
            clinical_note_suggestion: 'AI Not',
            bbox: { x: 0.3, y: 0.5, w: 0.1, h: 0.1 },
          },
        ],
        clahe_image_data_url: 'data:image/png;base64,iVBORw0KGgo=',
        heatmap_image_data_url: 'data:image/png;base64,iVBORw0KGgo=',
        annotated_image_data_url: 'data:image/png;base64,iVBORw0KGgo=',
      },
    });

    vi.mocked(aiClinicalApi.generateAiTreatmentPlan).mockResolvedValue({
      treatment_plan_id: 501,
      plan_title: 'AI Destekli Önceliklendirilmiş Tedavi Planı',
      status: 'DRAFT',
      created_findings_count: 1,
      scheduled_items_count: 1,
      total_estimated_cost: 4200,
      scheduling_rationale_tr: 'Faz I önceliklendirildi.',
      steps: [
        {
          sequence_order: 1,
          tooth_number: 36,
          clinical_phase_tr: 'Faz I — Endodontik Pulpa Kontrolü',
          procedure_name: 'Kanal Tedavisi (Endodonti)',
          priority_score: 110.1,
          estimated_cost: 4200,
        },
      ],
    });

    vi.mocked(aiClinicalApi.getPatientTriageLogs).mockResolvedValue([
      {
        id: 77,
        clinic_id: 1,
        patient_id: 7,
        mode: 'PRE_VISIT',
        patient_message: 'Gece uyandıran şiddetli ağrı',
        pain_scale: 9,
        urgency_score: 88,
        triage_level: 'EMERGENCY_IMMEDIATE',
        triage_badge_tr: '🔴 ACİL KLİNİK MÜDAHALE',
        recommended_department: 'Endodonti',
        assistant_reply_tr: 'Acil başvurun.',
        red_flag_alerts: ['Alerji uyarısı'],
        probable_conditions: ['İrreversible Pulpitis (%88)'],
        is_reviewed_by_doctor: false,
        created_at: '2026-12-26T10:00:00Z',
      },
    ]);

    render(
      <QueryClientProvider client={queryClient}>
        <div>
          <AiRadiologyCariesPanel patientId={7} allowApplyToOdontogram={true} />
          <DoctorPatientTriageHistoryCard patientId={7} />
        </div>
      </QueryClientProvider>
    );

    expect(await screen.findByText(/Gece uyandıran şiddetli ağrı/i)).toBeInTheDocument();

    fireEvent.click(await screen.findByRole('button', { name: /Bitewing Azı Çürüğü/i }));
    const synthBtn = await screen.findByRole('button', {
      name: /Bulgulardan Sıralı Tedavi Planı Oluştur/i,
    });
    fireEvent.click(synthBtn);

    expect(
      await screen.findByText(/AI Destekli Önceliklendirilmiş Tedavi Planı/i)
    ).toBeInTheDocument();
  });
});

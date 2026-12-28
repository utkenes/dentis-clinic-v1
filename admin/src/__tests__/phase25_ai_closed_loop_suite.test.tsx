import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { AiRadiologyCariesPanel } from '../features/clinical-ai/AiRadiologyCariesPanel';
import { DoctorGlobalTriageQueueCard } from '../features/clinical-ai/DoctorGlobalTriageQueueCard';
import { DoctorPatientPrescriptionsTab } from '../features/doctor/workspaceTabs/DoctorPatientPrescriptionsTab';
import { PatientBookAppointmentPage } from '../features/patient/PatientBookAppointmentPage';
import { aiClinicalApi } from '../lib/api/aiClinicalApi';
import { prescriptionsApi } from '../lib/api/prescriptionsApi';
import { patientsApi } from '../lib/api/patientsApi';

vi.mock('../lib/api/aiClinicalApi', () => ({
  aiClinicalApi: {
    getRadiologyPresets: vi.fn(),
    getRadiologyBenchmark: vi.fn(),
    getRadiologyScanHistory: vi.fn(),
    analyzePresetRadiograph: vi.fn(),
    analyzeUploadedDentalImage: vi.fn(),
    applyDetectionToOdontogram: vi.fn(),
    generateAiTreatmentPlan: vi.fn(),
    getPatientTriageLogs: vi.fn(),
    getClinicTriageQueue: vi.fn(),
    markTriageLogReviewed: vi.fn(),
    getPatientClinicalContext: vi.fn(),
    askClinicalAssistant: vi.fn(),
    checkPrescriptionSafety: vi.fn(),
  },
}));

vi.mock('../lib/api/prescriptionsApi', () => ({
  prescriptionsApi: {
    getDoctorPatientPrescriptions: vi.fn(),
    createDraft: vi.fn(),
    updateDraft: vi.fn(),
    issuePrescription: vi.fn(),
    cancelPrescription: vi.fn(),
  },
}));

vi.mock('../lib/api/patientsApi', () => ({
  patientsApi: {
    getMyDoctors: vi.fn(),
    getMyDoctorServices: vi.fn(),
    getMyAvailability: vi.fn(),
  },
}));

describe('Phase 22-25: Closed-Loop Dental AI Benchmark, Triage Queue & Pharmacology Suite', () => {
  let queryClient: QueryClient;

  beforeEach(() => {
    vi.clearAllMocks();
    queryClient = new QueryClient({
      defaultOptions: { queries: { retry: false, gcTime: 0 } },
    });
  });

  it('displays live mIoU / F1 detector benchmark report and longitudinal radiology scan archive', async () => {
    vi.mocked(aiClinicalApi.getRadiologyPresets).mockResolvedValue([]);
    vi.mocked(aiClinicalApi.getRadiologyScanHistory).mockResolvedValue([
      {
        id: 12,
        clinic_id: 1,
        patient_id: 7,
        analysis_id: 'scan-12',
        source_label: 'Kalibrasyon: multi_caries_screening',
        modality: 'xray_radiograph',
        pipeline_version: 'Watershed-Gabor-CLAHE-BlackHat-NMS-v2.5',
        segmented_crown_count: 16,
        lesion_count: 3,
        caries_count: 3,
        max_icdas_score: 6,
        max_pulp_proximity: 78.4,
        overall_risk_level: 'HIGH',
        summary_tr: '3 çürük saptandı.',
        detected_teeth: [15, 24, 46],
        progression_note_tr: '⚠ Önceki taramaya göre ilerleme (+1 çürük, maks ICDAS 4 → 6)',
        created_at: '2026-12-28T10:00:00Z',
      },
    ]);

    vi.mocked(aiClinicalApi.getRadiologyBenchmark).mockResolvedValue({
      pipeline_version: 'Watershed-Gabor-CLAHE-BlackHat-NMS-v2.5',
      iou_match_threshold: 0.35,
      total_cases: 8,
      total_ground_truth_lesions: 18,
      true_positives: 15,
      false_positives: 0,
      false_negatives: 3,
      precision_percent: 100.0,
      recall_percent: 83.3,
      f1_score_percent: 90.9,
      mean_iou_percent: 51.1,
      average_latency_ms: 104.2,
      cases: [],
    });

    render(
      <QueryClientProvider client={queryClient}>
        <AiRadiologyCariesPanel patientId={7} allowApplyToOdontogram={true} />
      </QueryClientProvider>
    );

    const benchBtn = await screen.findByRole('button', { name: /mIoU \/ F1 Karnesi/i });
    fireEvent.click(benchBtn);

    expect(await screen.findByText(/%90.9/i)).toBeInTheDocument();
    expect(screen.getByText(/%100/i)).toBeInTheDocument();

    const archiveBtn = await screen.findByRole('button', { name: /Tarama Arşivi \(1\)/i });
    fireEvent.click(archiveBtn);
    expect(
      await screen.findByText(/Önceki taramaya göre ilerleme/i)
    ).toBeInTheDocument();
  });

  it('renders DoctorGlobalTriageQueueCard and marks urgent alert as reviewed', async () => {
    vi.mocked(aiClinicalApi.getClinicTriageQueue).mockResolvedValue([
      {
        id: 301,
        clinic_id: 1,
        patient_id: 9,
        patient_full_name: 'Zeynep Yılmaz',
        patient_phone: '05551234567',
        mode: 'PRE_VISIT',
        patient_message: 'Yanağımda şiddetli şişlik ve gece zonklaması var',
        pain_scale: 9,
        urgency_score: 91,
        triage_level: 'EMERGENCY_IMMEDIATE',
        triage_badge_tr: 'ACİL MÜDAHALE',
        recommended_department: 'Endodonti',
        assistant_reply_tr: 'Acil kliniğe başvurun.',
        red_flag_alerts: ['Fasiyal selülit / apse riski'],
        probable_conditions: ['Akut Apikal Apse (%90)'],
        is_reviewed_by_doctor: false,
        created_at: '2026-12-28T11:00:00Z',
      },
    ]);
    vi.mocked(aiClinicalApi.markTriageLogReviewed).mockResolvedValue({} as any);

    render(
      <MemoryRouter>
        <DoctorGlobalTriageQueueCard />
      </MemoryRouter>
    );

    expect(await screen.findByText(/Zeynep Yılmaz/i)).toBeInTheDocument();
    expect(screen.getByText(/91\/100/i)).toBeInTheDocument();

    const reviewBtn = screen.getByRole('button', { name: /İncelendi/i });
    fireEvent.click(reviewBtn);

    await waitFor(() => {
      expect(aiClinicalApi.markTriageLogReviewed).toHaveBeenCalledWith(301);
    });
  });

  it('flags Penicillin contraindication in prescription modal and swaps to Clindamycin in 1 click', async () => {
    vi.mocked(prescriptionsApi.getDoctorPatientPrescriptions).mockResolvedValue([]);
    vi.mocked(aiClinicalApi.checkPrescriptionSafety)
      .mockResolvedValueOnce({
        patient_id: 7,
        overall_safety_status: 'CRITICAL_CONTRAINDICATION',
        patient_allergies_summary: 'Penisilin Alerjisi',
        patient_conditions_summary: 'Yok',
        active_prescriptions_checked: [],
        alerts: [
          {
            medication_name: 'Amoksisilin+Klavulanat 1000 mg',
            severity: 'CRITICAL',
            interaction_type: 'ALLERGY_CONTRAINDICATION',
            reason_tr: 'Penisilin alerjisi nedeniyle Beta-Laktam kontrendikedir.',
            safe_alternative_tr: 'Klindamisin 300 mg (3x1)',
          },
        ],
        summary_tr: 'Kritik alerji çakışması saptandı!',
      })
      .mockResolvedValueOnce({
        patient_id: 7,
        overall_safety_status: 'SAFE',
        patient_allergies_summary: 'Penisilin Alerjisi',
        patient_conditions_summary: 'Yok',
        active_prescriptions_checked: [],
        alerts: [],
        summary_tr: 'Güvenli reçete kombinasyonu.',
      });

    render(<DoctorPatientPrescriptionsTab patientId={7} />);

    const newRxBtn = await screen.findByRole('button', { name: /Yeni Reçete Yaz/i });
    fireEvent.click(newRxBtn);

    const quickAmoxBtn = await screen.findByRole('button', {
      name: /\+ Amoksisilin\+Klavulanat 1000 mg/i,
    });
    fireEvent.click(quickAmoxBtn);

    expect(
      await screen.findByText(/Penisilin alerjisi nedeniyle Beta-Laktam kontrendikedir/i)
    ).toBeInTheDocument();

    const swapBtn = screen.getByRole('button', { name: /Alternatifle Değiştir/i });
    fireEvent.click(swapBtn);

    expect(await screen.findByText(/Güvenli reçete kombinasyonu/i)).toBeInTheDocument();
  });

  it('auto-selects matching specialty doctor and pre-fills notes from AI Triage booking link', async () => {
    vi.mocked(patientsApi.getMyDoctors).mockResolvedValue([
      {
        id: 1,
        clinic_id: 1,
        first_name: 'Ahmet',
        last_name: 'Yıldız',
        specialty: 'Ortodonti',
        is_active: true,
      } as any,
      {
        id: 2,
        clinic_id: 1,
        first_name: 'Selin',
        last_name: 'Kaya',
        specialty: 'Endodonti',
        is_active: true,
      } as any,
    ]);
    vi.mocked(patientsApi.getMyDoctorServices).mockResolvedValue([
      { id: 10, clinic_id: 1, name: 'Kanal Tedavisi', duration_minutes: 45, price: 3500 } as any,
    ]);
    vi.mocked(patientsApi.getMyAvailability).mockResolvedValue({ slots: [] } as any);

    render(
      <MemoryRouter
        initialEntries={[
          '/patient/book?department=Endodonti&urgency=86&badge=AC%C4%B0L&summary=Gece%20zonklayan%20a%C4%9Fr%C4%B1',
        ]}
      >
        <PatientBookAppointmentPage />
      </MemoryRouter>
    );

    expect(
      await screen.findByText(/AI Triyaj Öncelikli Randevu Yönlendirmesi/i)
    ).toBeInTheDocument();

    await waitFor(() => {
      expect(patientsApi.getMyDoctorServices).toHaveBeenCalledWith(2);
    });
  });
});

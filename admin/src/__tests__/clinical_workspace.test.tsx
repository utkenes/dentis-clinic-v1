import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { ClinicalWorkspaceModal } from '../features/patients/ClinicalWorkspaceModal';
import { clinicalApi } from '../lib/api/clinicalApi';
import { doctorsApi } from '../lib/api/doctorsApi';
import { servicesApi } from '../lib/api/servicesApi';
import { Patient } from '../types';
import { ToothFinding, TreatmentPlan, ClinicalNote, ClinicalHistoryResponse } from '../types/clinical';

vi.mock('../lib/api/clinicalApi', () => ({
  clinicalApi: {
    getClinicalRecord: vi.fn(),
    getOdontogramFindings: vi.fn(),
    createToothFinding: vi.fn(),
    deleteToothFinding: vi.fn(),
    getTreatmentPlans: vi.fn(),
    createTreatmentPlan: vi.fn(),
    addTreatmentPlanItem: vi.fn(),
    updateTreatmentPlanItem: vi.fn(),
    deleteTreatmentPlanItem: vi.fn(),
    getClinicalProcedures: vi.fn(),
    recordClinicalProcedure: vi.fn(),
    getClinicalNotes: vi.fn(),
    createClinicalNote: vi.fn(),
    getClinicalHistory: vi.fn(),
  },
}));

vi.mock('../lib/api/doctorsApi', () => ({
  doctorsApi: {
    getDoctors: vi.fn(),
  },
}));

vi.mock('../lib/api/servicesApi', () => ({
  servicesApi: {
    getServices: vi.fn(),
  },
}));

describe('Clinical Workspace Component Suite', () => {
  let queryClient: QueryClient;

  beforeEach(() => {
    vi.clearAllMocks();
    queryClient = new QueryClient({
      defaultOptions: { queries: { retry: false, gcTime: 0 } },
    });
  });

  const mockPatient: Patient = {
    id: 1,
    clinic_id: 10,
    user_id: 100,
    first_name: 'Ahmet',
    last_name: 'Yılmaz',
    phone: '05551112233',
    email: 'ahmet@example.com',
    appointment_count: 2,
    created_at: '2026-08-20T10:00:00Z',
  };

  const mockFindings: ToothFinding[] = [
    {
      id: 10,
      clinic_id: 10,
      patient_id: 1,
      clinical_record_id: 100,
      tooth_number: 16,
      finding_type: 'caries',
      surface: 'occlusal',
      notes: 'Çürük var',
      status: 'ACTIVE',
      created_by_user_id: 2,
      created_at: '2026-08-25T10:00:00Z',
      updated_at: '2026-08-25T10:00:00Z',
    },
  ];

  const mockPlans: TreatmentPlan[] = [
    {
      id: 20,
      clinic_id: 10,
      patient_id: 1,
      clinical_record_id: 100,
      title: 'Dolgu Tedavisi',
      description: '16 Numaralı diş dolgusu',
      status: 'ACTIVE',
      created_by_user_id: 2,
      created_at: '2026-08-25T10:00:00Z',
      updated_at: '2026-08-25T10:00:00Z',
      items: [
        {
          id: 201,
          clinic_id: 10,
          treatment_plan_id: 20,
          tooth_number: 16,
          procedure_name: 'Kompozit Dolgu',
          status: 'PLANNED',
          sequence_order: 1,
          created_at: '2026-08-25T10:00:00Z',
          updated_at: '2026-08-25T10:00:00Z',
        },
      ],
    },
  ];

  const mockNotes: ClinicalNote[] = [
    {
      id: 30,
      clinic_id: 10,
      patient_id: 1,
      clinical_record_id: 100,
      author_user_id: 2,
      note_type: 'EXAMINATION',
      content: 'Hasta muayene edildi.',
      created_at: '2026-08-25T10:00:00Z',
      updated_at: '2026-08-25T10:00:00Z',
    },
  ];

  const mockHistory: ClinicalHistoryResponse = {
    items: [
      {
        id: 'finding-10',
        type: 'finding',
        date: '2026-08-25T10:00:00Z',
        title: 'Diş #16 (occlusal) Bulgusu: CARIES',
        description: 'Çürük var',
        tooth_number: 16,
        actor_name: 'Dr. Mehmet Kaya',
      },
    ],
  };

  it('renders clinical workspace modal, displays patient header and switches tabs', async () => {
    vi.mocked(clinicalApi.getOdontogramFindings).mockResolvedValue(mockFindings);
    vi.mocked(clinicalApi.getTreatmentPlans).mockResolvedValue(mockPlans);
    vi.mocked(clinicalApi.getClinicalNotes).mockResolvedValue(mockNotes);
    vi.mocked(clinicalApi.getClinicalProcedures).mockResolvedValue([]);
    vi.mocked(clinicalApi.getClinicalHistory).mockResolvedValue(mockHistory);
    vi.mocked(doctorsApi.getDoctors).mockResolvedValue([]);
    vi.mocked(servicesApi.getServices).mockResolvedValue([]);

    render(
      <QueryClientProvider client={queryClient}>
        <ClinicalWorkspaceModal patient={mockPatient} isOpen={true} onClose={vi.fn()} />
      </QueryClientProvider>
    );

    // Patient Header Check
    expect(await screen.findByText('Klinik Hasta Dosyası - Ahmet Yılmaz')).toBeInTheDocument();
    expect(screen.getByText('Hasta ID #1 • Tel: 05551112233 • ahmet@example.com')).toBeInTheDocument();

    // Tab buttons check
    expect(screen.getByRole('button', { name: /Genel Bakış/i })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Odontogram/i })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Tedavi Planları/i })).toBeInTheDocument();

    // Switch to Odontogram tab
    fireEvent.click(screen.getByRole('button', { name: /Odontogram/i }));
    expect(await screen.findByText('Diş Şeması (Odontogram - FDI Notation)')).toBeInTheDocument();
    expect(screen.getByText('Diş #16 Klinik Bulguları')).toBeInTheDocument();
    expect(screen.getByText('Çürük var')).toBeInTheDocument();

    // Switch to Treatment Plans tab
    fireEvent.click(screen.getByRole('button', { name: /Tedavi Planları/i }));
    expect(await screen.findByText('Hasta Tedavi Planları')).toBeInTheDocument();
    expect(screen.getByText('Dolgu Tedavisi')).toBeInTheDocument();

    // Switch to Clinical Notes tab
    fireEvent.click(screen.getByRole('button', { name: /Klinik Notlar/i }));
    expect(await screen.findByText('Hasta muayene edildi.')).toBeInTheDocument();

    // Switch to History tab
    fireEvent.click(screen.getByRole('button', { name: /Klinik Geçmiş/i }));
    expect(await screen.findByText('Kronolojik Klinik Geçmiş (Timeline)')).toBeInTheDocument();
    expect(screen.getByText('Diş #16 (occlusal) Bulgusu: CARIES')).toBeInTheDocument();
  });
});

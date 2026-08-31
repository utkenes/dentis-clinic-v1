import { render, screen, waitFor } from '@testing-library/react';
import { BrowserRouter } from 'react-router-dom';
import { vi, describe, it, expect, beforeEach } from 'vitest';
import { DoctorPatientPrescriptionsTab } from '../features/doctor/workspaceTabs/DoctorPatientPrescriptionsTab';
import { DoctorPatientInstructionsTab } from '../features/doctor/workspaceTabs/DoctorPatientInstructionsTab';
import { DoctorPatientLabJobsTab } from '../features/doctor/workspaceTabs/DoctorPatientLabJobsTab';
import { DoctorPatientRecallsTasksTab } from '../features/doctor/workspaceTabs/DoctorPatientRecallsTasksTab';
import { PatientPrescriptionsPage } from '../pages/patient/PatientPrescriptionsPage';
import { prescriptionsApi } from '../lib/api/prescriptionsApi';
import { instructionsApi } from '../lib/api/instructionsApi';
import { labsApi } from '../lib/api/labsApi';
import { recallsApi } from '../lib/api/recallsApi';
import { tasksApi } from '../lib/api/tasksApi';
import { PrescriptionStatus, LabJobStatus, LabJobType, RecallStatus, RecallType, TaskStatus, PriorityLevel } from '../types';

vi.mock('../lib/api/prescriptionsApi');
vi.mock('../lib/api/instructionsApi');
vi.mock('../lib/api/labsApi');
vi.mock('../lib/api/recallsApi');
vi.mock('../lib/api/tasksApi');

describe('Phase 14 Clinical Workflows Frontend Suite', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('renders Doctor Patient Prescriptions Tab and hides edit button for ISSUED prescriptions', async () => {
    vi.mocked(prescriptionsApi.getDoctorPatientPrescriptions).mockResolvedValue([
      {
        id: 101,
        clinic_id: 1,
        patient_id: 1,
        doctor_id: 1,
        created_by_user_id: 1,
        status: PrescriptionStatus.ISSUED,
        notes: 'Gargara yapınız',
        issued_at: '2026-08-30T10:00:00Z',
        created_at: '2026-08-30T09:00:00Z',
        updated_at: '2026-08-30T10:00:00Z',
        items: [
          {
            id: 1,
            prescription_id: 101,
            medication_name: 'Paracetamol 500mg',
            dosage: '500 mg',
            route: 'oral',
            frequency: '2x daily',
            duration: '5 days',
            instructions: 'Tok',
            sort_order: 0,
            created_at: '2026-08-30T09:00:00Z',
          },
        ],
      },
    ]);

    render(
      <BrowserRouter>
        <DoctorPatientPrescriptionsTab patientId={1} />
      </BrowserRouter>
    );

    await waitFor(() => {
      expect(screen.getByText('#RX-101')).toBeInTheDocument();
      expect(screen.getByText('Paracetamol 500mg')).toBeInTheDocument();
      expect(screen.getByText('Resmileşti (ISSUED)')).toBeInTheDocument();
    });

    // ISSUED prescriptions must NOT have a "Düzenle" button
    expect(screen.queryByText('Düzenle')).not.toBeInTheDocument();
  });

  it('renders Doctor Patient Instructions Tab with issued care instruction snapshot', async () => {
    vi.mocked(instructionsApi.getDoctorPatientInstructions).mockResolvedValue([
      {
        id: 201,
        clinic_id: 1,
        patient_id: 1,
        doctor_id: 1,
        title: 'Çekim Sonrası Bakım',
        content_snapshot: '1. Tamponu 30 dk ısırınız. 2. Sıcak gıda yemeyiniz.',
        issued_at: '2026-08-30T12:00:00Z',
        created_by_user_id: 1,
        created_at: '2026-08-30T12:00:00Z',
      },
    ]);
    vi.mocked(instructionsApi.getDoctorTemplates).mockResolvedValue([]);

    render(
      <BrowserRouter>
        <DoctorPatientInstructionsTab patientId={1} />
      </BrowserRouter>
    );

    await waitFor(() => {
      expect(screen.getByText('Çekim Sonrası Bakım')).toBeInTheDocument();
      expect(screen.getByText(/Tamponu 30 dk ısırınız/i)).toBeInTheDocument();
    });
  });

  it('renders Doctor Patient Lab Jobs Tab with derived overdue badge', async () => {
    vi.mocked(labsApi.getDoctorLabJobs).mockResolvedValue([
      {
        id: 301,
        clinic_id: 1,
        patient_id: 1,
        doctor_id: 1,
        lab_id: 1,
        job_type: LabJobType.CROWN,
        status: LabJobStatus.SENT_TO_LAB,
        is_overdue: true,
        patient_status_text: 'Laboratuvarda hazırlanıyor',
        tooth_numbers: '11,12',
        material: 'Zirconia',
        shade: 'A2',
        expected_return_date: '2026-08-25',
        created_by_user_id: 1,
        created_at: '2026-08-20T10:00:00Z',
        updated_at: '2026-08-20T10:00:00Z',
        lab: {
          id: 1,
          clinic_id: 1,
          name: 'DentArt Lab',
          is_active: true,
          created_at: '2026-01-01T00:00:00Z',
          updated_at: '2026-01-01T00:00:00Z',
        },
      },
    ]);
    vi.mocked(labsApi.getDentalLabs).mockResolvedValue([]);

    render(
      <BrowserRouter>
        <DoctorPatientLabJobsTab patientId={1} />
      </BrowserRouter>
    );

    await waitFor(() => {
      expect(screen.getByText('#LAB-301')).toBeInTheDocument();
      expect(screen.getByText('DentArt Lab')).toBeInTheDocument();
      expect(screen.getByText('Gecikmiş (Laboratuvarda)')).toBeInTheDocument();
      expect(screen.getByText('Laboratuvarda hazırlanıyor')).toBeInTheDocument();
    });
  });

  it('renders Doctor Patient Recalls and Tasks Tab correctly', async () => {
    vi.mocked(recallsApi.getDoctorRecalls).mockResolvedValue([
      {
        id: 401,
        clinic_id: 1,
        patient_id: 1,
        doctor_id: 1,
        recall_type: RecallType.ROUTINE_CHECKUP,
        due_date: '2026-09-15',
        is_overdue: false,
        status: RecallStatus.OPEN,
        priority: PriorityLevel.NORMAL,
        created_by_user_id: 1,
        created_at: '2026-08-31T10:00:00Z',
        updated_at: '2026-08-31T10:00:00Z',
      },
    ]);
    vi.mocked(tasksApi.getDoctorTasks).mockResolvedValue([
      {
        id: 501,
        clinic_id: 1,
        patient_id: 1,
        title: 'Panoramik röntgen incele',
        status: TaskStatus.OPEN,
        priority: PriorityLevel.HIGH,
        is_overdue: false,
        created_by_user_id: 1,
        created_at: '2026-08-31T10:00:00Z',
        updated_at: '2026-08-31T10:00:00Z',
      },
    ]);

    render(
      <BrowserRouter>
        <DoctorPatientRecallsTasksTab patientId={1} />
      </BrowserRouter>
    );

    await waitFor(() => {
      expect(screen.getByText('ROUTINE_CHECKUP')).toBeInTheDocument();
      expect(screen.getByText('Panoramik röntgen incele')).toBeInTheDocument();
    });
  });

  it('renders Patient Prescriptions Page for patient view', async () => {
    vi.mocked(prescriptionsApi.getPatientPrescriptions).mockResolvedValue([
      {
        id: 601,
        clinic_id: 1,
        patient_id: 1,
        doctor_id: 1,
        created_by_user_id: 1,
        status: PrescriptionStatus.ISSUED,
        issued_at: '2026-08-30T10:00:00Z',
        created_at: '2026-08-30T09:00:00Z',
        updated_at: '2026-08-30T10:00:00Z',
        items: [
          {
            id: 1,
            prescription_id: 601,
            medication_name: 'Amoxicillin 1000mg',
            dosage: '1000 mg',
            frequency: '2x daily',
            duration: '7 days',
            sort_order: 0,
            created_at: '2026-08-30T09:00:00Z',
          },
        ],
      },
    ]);

    render(
      <BrowserRouter>
        <PatientPrescriptionsPage />
      </BrowserRouter>
    );

    await waitFor(() => {
      expect(screen.getByText('#RX-601')).toBeInTheDocument();
      expect(screen.getByText('Amoxicillin 1000mg')).toBeInTheDocument();
      expect(screen.getByText('Resmileşti')).toBeInTheDocument();
    });
  });
});

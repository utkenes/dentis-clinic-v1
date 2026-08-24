import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { PatientPreferencesModal } from '../features/patients/PatientPreferencesModal';
import { patientsApi } from '../lib/api/patientsApi';
import { Patient } from '../types';

vi.mock('../lib/api/patientsApi', () => ({
  patientsApi: {
    getPatientPreferences: vi.fn(),
    updatePatientPreferences: vi.fn(),
  },
}));

describe('Patient Preferences Component Suite', () => {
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
    appointment_count: 3,
    created_at: '2026-08-20T10:00:00Z',
  };

  const mockPreferences = {
    id: 1,
    patient_id: 1,
    clinic_id: 10,
    email_enabled: true,
    sms_enabled: true,
    in_app_enabled: true,
    appointment_reminders_enabled: true,
    created_at: '2026-08-20T10:00:00Z',
    updated_at: '2026-08-20T10:00:00Z',
  };

  it('renders patient preferences modal and toggles channel options', async () => {
    vi.mocked(patientsApi.getPatientPreferences).mockResolvedValue(mockPreferences);
    vi.mocked(patientsApi.updatePatientPreferences).mockResolvedValue({
      ...mockPreferences,
      email_enabled: false,
    });

    render(
      <QueryClientProvider client={queryClient}>
        <PatientPreferencesModal patient={mockPatient} isOpen={true} onClose={vi.fn()} />
      </QueryClientProvider>
    );

    expect(await screen.findByText('İletişim Tercihleri: Ahmet Yılmaz')).toBeInTheDocument();
    expect(await screen.findByText('E-Posta Bildirimleri (EMAIL)')).toBeInTheDocument();
    expect(screen.getByText('Kısa Mesaj (SMS)')).toBeInTheDocument();

    const checkboxes = screen.getAllByRole('checkbox');
    expect(checkboxes.length).toBe(4);
    expect((checkboxes[0] as HTMLInputElement).checked).toBe(true);

    fireEvent.click(checkboxes[0]);
    expect((checkboxes[0] as HTMLInputElement).checked).toBe(false);

    const submitBtn = screen.getByRole('button', { name: /Tercihleri Kaydet/i });
    fireEvent.click(submitBtn);

    await waitFor(() => {
      expect(patientsApi.updatePatientPreferences).toHaveBeenCalledWith(1, {
        email_enabled: false,
        sms_enabled: true,
        in_app_enabled: true,
        appointment_reminders_enabled: true,
      });
    });

    expect(await screen.findByText('Hasta iletişim tercihleri başarıyla güncellendi.')).toBeInTheDocument();
  });
});

import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { BrowserRouter } from 'react-router-dom';
import { AppointmentsPage } from '../features/appointments/AppointmentsPage';
import { appointmentsApi } from '../lib/api/appointmentsApi';
import { doctorsApi } from '../lib/api/doctorsApi';
import { AppointmentStatus } from '../types';

vi.mock('../lib/api/appointmentsApi', () => ({
  appointmentsApi: {
    getAppointments: vi.fn(),
    getAppointmentById: vi.fn(),
    updateStatus: vi.fn(),
  },
}));

vi.mock('../lib/api/doctorsApi', () => ({
  doctorsApi: {
    getDoctors: vi.fn(),
  },
}));

describe('Appointment Lifecycle UX Component Suite', () => {
  let queryClient: QueryClient;

  beforeEach(() => {
    vi.clearAllMocks();
    queryClient = new QueryClient({
      defaultOptions: { queries: { retry: false, gcTime: 0 } },
    });
    vi.mocked(doctorsApi.getDoctors).mockResolvedValue([]);
  });

  const mockAppointments = [
    {
      id: 10,
      clinic_id: 1,
      patient_id: 2,
      doctor_id: 3,
      service_id: 4,
      start_datetime: '2026-08-25T10:00:00Z',
      end_datetime: '2026-08-25T10:30:00Z',
      status: AppointmentStatus.PENDING,
      created_at: '2026-08-20T10:00:00Z',
      updated_at: '2026-08-20T10:00:00Z',
      patient: { id: 2, first_name: 'Zeynep', last_name: 'Kaya', phone: '05559998877' },
      doctor: { id: 3, first_name: 'Ali', last_name: 'Demir', specialty: 'Genel Diş' },
      service: { id: 4, name: 'Diş Muayenesi', duration_minutes: 30 },
    },
  ];

  it('renders PENDING appointment actions and triggers status update', async () => {
    vi.mocked(appointmentsApi.getAppointments).mockResolvedValue(mockAppointments as any);
    vi.mocked(appointmentsApi.updateStatus).mockResolvedValue({
      ...mockAppointments[0],
      status: AppointmentStatus.CONFIRMED,
    } as any);

    render(
      <QueryClientProvider client={queryClient}>
        <BrowserRouter>
          <AppointmentsPage />
        </BrowserRouter>
      </QueryClientProvider>
    );

    expect(await screen.findByText('Zeynep Kaya')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Onayla/i })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /İptal/i })).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: /Onayla/i }));

    await waitFor(() => {
      expect(appointmentsApi.updateStatus).toHaveBeenCalledWith(10, AppointmentStatus.CONFIRMED);
    });
  });

  it('surfaces backend 409 Conflict error details when transition fails', async () => {
    vi.mocked(appointmentsApi.getAppointments).mockResolvedValue(mockAppointments as any);
    vi.mocked(appointmentsApi.updateStatus).mockRejectedValue({
      response: {
        status: 409,
        data: { detail: 'Randevu durumu gecersiz gecis nedeniyle güncellenemedi.' },
      },
    });

    render(
      <QueryClientProvider client={queryClient}>
        <BrowserRouter>
          <AppointmentsPage />
        </BrowserRouter>
      </QueryClientProvider>
    );

    expect(await screen.findByText('Zeynep Kaya')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: /Onayla/i }));

    expect(
      await screen.findByText('Randevu durumu gecersiz gecis nedeniyle güncellenemedi.')
    ).toBeInTheDocument();
  });
});

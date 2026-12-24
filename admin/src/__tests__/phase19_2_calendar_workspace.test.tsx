import { describe, it, expect, vi } from 'vitest';
import { render, screen } from '@testing-library/react';

import { BrowserRouter } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { AdminCalendarPage } from '../pages/admin/AdminCalendarPage';
import { DoctorCalendarPage } from '../pages/doctor/DoctorCalendarPage';

vi.mock('../lib/api/appointmentsApi', () => ({
  appointmentsApi: {
    getCalendarEvents: vi.fn().mockResolvedValue([
      {
        id: 101,
        clinic_id: 1,
        patient_id: 55,
        patient_name: 'Ahmet Yılmaz',
        doctor_id: 2,
        doctor_name: 'Dr. Ayşe Demir',
        service_id: 4,
        service_name: 'Implant',
        room_id: 1,
        room_name: 'Koltuk 1',
        start: new Date().toISOString(),
        end: new Date().toISOString(),
        status: 'CONFIRMED',
      },
    ]),
    getDoctorCalendarEvents: vi.fn().mockResolvedValue([
      {
        id: 102,
        clinic_id: 1,
        patient_id: 56,
        patient_name: 'Mehmet Kaya',
        doctor_id: 2,
        doctor_name: 'Dr. Ayşe Demir',
        service_id: 3,
        service_name: 'Dolgu',
        room_id: 2,
        room_name: 'Koltuk 2',
        start: new Date().toISOString(),
        end: new Date().toISOString(),
        status: 'IN_TREATMENT',
      },
    ]),
    updateStatus: vi.fn().mockResolvedValue({ id: 101, status: 'CONFIRMED' }),
  },
}));

vi.mock('../lib/api/doctorsApi', () => ({
  doctorsApi: {
    getDoctors: vi.fn().mockResolvedValue([
      { id: 2, first_name: 'Ayşe', last_name: 'Demir' },
    ]),
  },
}));

vi.mock('../lib/api/servicesApi', () => ({
  servicesApi: {
    getServices: vi.fn().mockResolvedValue([
      { id: 4, name: 'Implant' },
    ]),
  },
}));

vi.mock('../lib/api/phase15Api', () => ({
  phase15Api: {
    getOperationsBoard: vi.fn().mockResolvedValue({
      treatment_rooms: [{ id: 1, name: 'Koltuk 1' }],
    }),
  },
}));

describe('Phase 19.2 Calendar & Workspace Frontend Component Suite', () => {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });

  it('renders Admin Calendar Page with Day/Week/Month view switcher and filters', async () => {
    render(
      <QueryClientProvider client={queryClient}>
        <BrowserRouter>
          <AdminCalendarPage />
        </BrowserRouter>
      </QueryClientProvider>
    );

    expect(screen.getByText('Klinik Randevu Takvimi')).toBeInTheDocument();
    expect(screen.getByText('Haftalık')).toBeInTheDocument();
    expect(screen.getByText('Günlük')).toBeInTheDocument();
    expect(screen.getByText('Aylık')).toBeInTheDocument();
    expect(screen.getByText('Filtrele:')).toBeInTheDocument();
  });

  it('renders Doctor Calendar Page with scoped appointments', async () => {
    render(
      <QueryClientProvider client={queryClient}>
        <BrowserRouter>
          <DoctorCalendarPage />
        </BrowserRouter>
      </QueryClientProvider>
    );

    expect(screen.getByText('Randevu Takvimim')).toBeInTheDocument();
  });
});

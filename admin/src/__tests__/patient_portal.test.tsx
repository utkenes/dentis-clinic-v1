import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen } from '@testing-library/react';
import { BrowserRouter } from 'react-router-dom';
import { PatientDashboardPage } from '../features/patient/PatientDashboardPage';
import { PatientBookAppointmentPage } from '../features/patient/PatientBookAppointmentPage';
import { PatientAppointmentsPage } from '../features/patient/PatientAppointmentsPage';
import { PatientProfilePage } from '../features/patient/PatientProfilePage';
import { PatientPreferencesPage } from '../features/patient/PatientPreferencesPage';
import { appointmentsApi } from '../lib/api/appointmentsApi';
import { patientsApi } from '../lib/api/patientsApi';
import { doctorsApi } from '../lib/api/doctorsApi';
import { servicesApi } from '../lib/api/servicesApi';
import { UserRole } from '../types';

vi.mock('../lib/auth/AuthContext', () => ({
  useAuth: () => ({
    user: {
      id: 1,
      email: 'patient@example.com',
      role: UserRole.PATIENT,
      patient_profile: {
        id: 1,
        first_name: 'Ahmet',
        last_name: 'Yılmaz',
        phone: '05321112233',
        email: 'patient@example.com',
      },
    },
    role: UserRole.PATIENT,
    token: 'fake-jwt-token',
    isAuthenticated: true,
    isLoading: false,
    login: vi.fn(),
    logout: vi.fn(),
    refetchUser: vi.fn(),
  }),
}));

vi.mock('../lib/api/appointmentsApi', () => ({
  appointmentsApi: {
    getMyAppointments: vi.fn(),
    createAppointment: vi.fn(),
    cancelAppointment: vi.fn(),
    getAvailability: vi.fn(),
  },
}));

vi.mock('../lib/api/patientsApi', () => ({
  patientsApi: {
    getMyProfile: vi.fn(),
    updateMyProfile: vi.fn(),
    getMyPreferences: vi.fn(),
    updateMyPreferences: vi.fn(),
  },
}));

vi.mock('../lib/api/doctorsApi', () => ({
  doctorsApi: {
    getPublicDoctors: vi.fn(),
  },
}));

vi.mock('../lib/api/servicesApi', () => ({
  servicesApi: {
    getPublicServices: vi.fn(),
  },
}));

describe('Patient Portal Frontend Component & Guard Suite', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('renders Patient Dashboard summary cards correctly', async () => {
    (appointmentsApi.getMyAppointments as any).mockResolvedValueOnce([]);

    render(
      <BrowserRouter>
        <PatientDashboardPage />
      </BrowserRouter>
    );

    expect(await screen.findByText(/Hoş Geldiniz, Ahmet/i)).toBeInTheDocument();
    expect(screen.getByText(/Sıradaki Randevunuz/i)).toBeInTheDocument();
    expect(screen.getByText(/Hızlı İşlemler/i)).toBeInTheDocument();
  });

  it('renders Patient Appointment Booking page options', async () => {
    (doctorsApi.getPublicDoctors as any).mockResolvedValueOnce([
      { id: 1, first_name: 'Selin', last_name: 'Demir', specialty: 'Diş Hekimi' },
    ]);
    (servicesApi.getPublicServices as any).mockResolvedValueOnce([
      { id: 1, name: 'Diş Muayenesi', duration_minutes: 30 },
    ]);

    render(
      <BrowserRouter>
        <PatientBookAppointmentPage />
      </BrowserRouter>
    );

    expect(await screen.findByText(/Doktor Seçimi/i)).toBeInTheDocument();
    expect(screen.getByText(/Hizmet Seçimi/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/Randevu Tarihi/i)).toBeInTheDocument();
  });

  it('renders Patient Appointments list page with filter tabs', async () => {
    (appointmentsApi.getMyAppointments as any).mockResolvedValueOnce([]);

    render(
      <BrowserRouter>
        <PatientAppointmentsPage />
      </BrowserRouter>
    );

    expect(await screen.findByText(/Randevularım/i)).toBeInTheDocument();
    expect(screen.getByText('Yaklaşan')).toBeInTheDocument();
    expect(screen.getByText('Geçmiş')).toBeInTheDocument();
    expect(screen.getByText('İptal Edilenler')).toBeInTheDocument();
  });

  it('renders Patient Profile page with patient details', async () => {
    (patientsApi.getMyProfile as any).mockResolvedValueOnce({
      id: 1,
      first_name: 'Ahmet',
      last_name: 'Yılmaz',
      email: 'patient@example.com',
      phone: '05321112233',
    });

    render(
      <BrowserRouter>
        <PatientProfilePage />
      </BrowserRouter>
    );

    expect(await screen.findByDisplayValue('Ahmet')).toBeInTheDocument();
    expect(screen.getByDisplayValue('Yılmaz')).toBeInTheDocument();
    expect(screen.getByDisplayValue('05321112233')).toBeInTheDocument();
  });

  it('renders Patient Preferences page with notification toggles', async () => {
    (patientsApi.getMyPreferences as any).mockResolvedValueOnce({
      id: 1,
      email_enabled: true,
      sms_enabled: true,
      in_app_enabled: true,
      appointment_reminders_enabled: true,
    });

    render(
      <BrowserRouter>
        <PatientPreferencesPage />
      </BrowserRouter>
    );

    expect(await screen.findByText(/E-Posta Bildirimleri/i)).toBeInTheDocument();
    expect(screen.getByText(/SMS Bildirimleri/i)).toBeInTheDocument();
    expect(screen.getByText(/Randevu Hatırlatmaları/i)).toBeInTheDocument();
  });
});

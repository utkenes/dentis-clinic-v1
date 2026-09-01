import { render, screen, waitFor } from '@testing-library/react';
import { BrowserRouter } from 'react-router-dom';
import { vi, describe, it, expect, beforeEach } from 'vitest';
import { AdminOperationsPage } from '../pages/admin/AdminOperationsPage';
import { AdminTreatmentRoomsPage } from '../pages/admin/AdminTreatmentRoomsPage';
import { DoctorTodayPage } from '../pages/doctor/DoctorTodayPage';
import { phase15Api } from '../lib/api/phase15Api';
import { OperationsBoard, TreatmentRoom, DoctorTodayResponse } from '../types/phase15';

vi.mock('../lib/api/phase15Api');

describe('Phase 15 Reception, Check-In & Chairside Operations Suite', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  const mockBoard: OperationsBoard = {
    summary: {
      date: '2026-08-31',
      total_today: 5,
      arrived_count: 1,
      waiting_count: 1,
      in_treatment_count: 1,
      completed_count: 1,
      no_show_count: 1,
      cancelled_count: 0,
      avg_waiting_time_minutes: 12.5,
    },
    upcoming: [
      {
        id: 1,
        clinic_id: 1,
        patient_id: 10,
        doctor_id: 2,
        service_id: 5,
        start_datetime: '2026-08-31T09:00:00Z',
        end_datetime: '2026-08-31T09:30:00Z',
        status: 'CONFIRMED',
        patient: { id: 10, first_name: 'Ahmet', last_name: 'Yılmaz', phone: '05551112233', email: 'ahmet@test.com' },
        doctor: { id: 2, first_name: 'Mehmet', last_name: 'Öz', specialty: 'Ortodonti' },
        service: { id: 5, name: 'Diş Çekimi', duration_minutes: 30 },
        is_late: false,
        late_minutes: 0,
        has_medical_warning: false,
      },
    ],
    arrived: [],
    waiting: [
      {
        id: 2,
        clinic_id: 1,
        patient_id: 11,
        doctor_id: 2,
        service_id: 5,
        start_datetime: '2026-08-31T10:00:00Z',
        end_datetime: '2026-08-31T10:30:00Z',
        status: 'WAITING',
        patient: { id: 11, first_name: 'Ayşe', last_name: 'Demir', phone: '05552223344', email: 'ayse@test.com' },
        doctor: { id: 2, first_name: 'Mehmet', last_name: 'Öz', specialty: 'Ortodonti' },
        service: { id: 5, name: 'Kanal Tedavisi', duration_minutes: 30 },
        is_late: true,
        late_minutes: 15,
        has_medical_warning: true,
        medical_warning_summary: 'Alerji: Penisilin',
      },
    ],
    in_treatment: [],
    completed: [],
    no_show: [],
    cancelled: [],
  };

  const mockRooms: TreatmentRoom[] = [
    {
      id: 101,
      clinic_id: 1,
      name: 'Koltuk 1',
      code: 'K-01',
      room_type: 'POLICLINIC',
      is_active: true,
      notes: 'Dolgu koltuğu',
      created_at: '2026-08-31T10:00:00Z',
      updated_at: '2026-08-31T10:00:00Z',
    },
  ];

  it('renders Admin Operations Board with summary KPI cards and patients', async () => {
    vi.mocked(phase15Api.getOperationsBoard).mockResolvedValue(mockBoard);
    vi.mocked(phase15Api.getTreatmentRooms).mockResolvedValue(mockRooms);

    render(
      <BrowserRouter>
        <AdminOperationsPage />
      </BrowserRouter>
    );

    await waitFor(() => {
      expect(screen.getByText('Canlı Klinik Operasyon Panosu')).toBeInTheDocument();
      expect(screen.getByText('Ahmet Yılmaz')).toBeInTheDocument();
      expect(screen.getByText('Ayşe Demir')).toBeInTheDocument();
      expect(screen.getByText('Alerji: Penisilin')).toBeInTheDocument();
    });
  });

  it('renders Admin Treatment Rooms Page and allows room management', async () => {
    vi.mocked(phase15Api.getTreatmentRooms).mockResolvedValue(mockRooms);

    render(
      <BrowserRouter>
        <AdminTreatmentRoomsPage />
      </BrowserRouter>
    );

    await waitFor(() => {
      expect(screen.getByText('Tedavi Odaları ve Koltuklar')).toBeInTheDocument();
      expect(screen.getByText('Koltuk 1')).toBeInTheDocument();
      expect(screen.getByText('Pasife Al')).toBeInTheDocument();
    });
  });

  it('renders Doctor Today chairside page and next appointment card', async () => {
    const mockDoctorToday: DoctorTodayResponse = {
      next_appointment: mockBoard.upcoming[0],
      waiting_patients: mockBoard.waiting,
      in_treatment_patients: [],
      completed_patients: [],
      total_today_count: 2,
    };
    vi.mocked(phase15Api.getDoctorToday).mockResolvedValue(mockDoctorToday);

    render(
      <BrowserRouter>
        <DoctorTodayPage />
      </BrowserRouter>
    );

    await waitFor(() => {
      expect(screen.getByText('Bugünkü Koltuk Başı Hastalarım')).toBeInTheDocument();
      expect(screen.getByText('Sıradaki Hasta / Koltuğa Çağrılacak')).toBeInTheDocument();
      expect(screen.getByText('Ahmet Yılmaz')).toBeInTheDocument();
      expect(screen.getByText('Tedaviye Başla')).toBeInTheDocument();
    });
  });
});

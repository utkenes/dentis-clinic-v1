import { render, screen } from '@testing-library/react';

import { describe, it, expect, vi, beforeEach } from 'vitest';
import { AdminOperationsPage } from '../pages/admin/AdminOperationsPage';
import { phase15Api } from '../lib/api/phase15Api';

vi.mock('../lib/api/phase15Api', () => ({
  phase15Api: {
    getOperationsBoard: vi.fn(),
    getTreatmentRooms: vi.fn(),
    checkInPatient: vi.fn(),
    moveToWaiting: vi.fn(),
    assignTreatmentRoom: vi.fn(),
    markNoShow: vi.fn(),
    cancelAppointmentOp: vi.fn(),
  },
}));

describe('Phase 19.1 Treatment Chair Occupancy & Notifications UX', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('renders AdminOperationsPage with Treatment Chair Occupancy Cards', async () => {
    const mockRooms = [
      { id: 101, clinic_id: 1, name: 'Koltuk 1', code: 'K-01', room_type: 'POLICLINIC', is_active: true },
      { id: 102, clinic_id: 1, name: 'Koltuk 2', code: 'K-02', room_type: 'POLICLINIC', is_active: true },
      { id: 103, clinic_id: 1, name: 'Koltuk 3', code: 'K-03', room_type: 'POLICLINIC', is_active: true },
    ];

    const mockBoard = {
      target_date: '2026-09-03',
      summary: {
        total_today: 10,
        arrived_count: 2,
        waiting_count: 2,
        in_treatment_count: 1,
        completed_count: 2,
        no_show_count: 1,
        cancelled_count: 1,
        avg_waiting_time_minutes: 12,
      },
      arrived: [
        {
          id: 1,
          patient_id: 5,
          doctor_id: 1,
          service_id: 1,
          treatment_room_id: null,
          start_datetime: '2026-09-03T13:45:00Z',
          end_datetime: '2026-09-03T14:15:00Z',
          status: 'ARRIVED',
          patient: { id: 5, first_name: 'Ahmet', last_name: 'Yılmaz' },
          doctor: { id: 1, first_name: 'Mehmet', last_name: 'Doktor' },
          service: { id: 1, name: 'Muayene' },
          treatment_room: null,
        },
      ],
      waiting: [
        {
          id: 2,
          patient_id: 4,
          doctor_id: 2,
          service_id: 3,
          treatment_room_id: 102,
          start_datetime: '2026-09-03T11:15:00Z',
          end_datetime: '2026-09-03T11:45:00Z',
          status: 'WAITING',
          patient: { id: 4, first_name: 'Zeynep', last_name: 'Kaya' },
          doctor: { id: 2, first_name: 'Ayşe', last_name: 'Doktor' },
          service: { id: 3, name: 'Kanal Tedavisi' },
          treatment_room: { id: 102, name: 'Koltuk 2' },
        },
      ],
      in_treatment: [
        {
          id: 3,
          patient_id: 3,
          doctor_id: 1,
          service_id: 2,
          treatment_room_id: 101,
          start_datetime: '2026-09-03T10:30:00Z',
          end_datetime: '2026-09-03T11:00:00Z',
          status: 'IN_TREATMENT',
          treatment_started_at: '2026-09-03T10:30:00Z',
          patient: { id: 3, first_name: 'Ali', last_name: 'Demir' },
          doctor: { id: 1, first_name: 'Mehmet', last_name: 'Doktor' },
          service: { id: 2, name: 'Kompozit Dolgu' },
          treatment_room: { id: 101, name: 'Koltuk 1' },
        },
      ],
      upcoming: [],
      completed: [],
      no_show: [],
    };

    (phase15Api.getTreatmentRooms as any).mockResolvedValue(mockRooms);
    (phase15Api.getOperationsBoard as any).mockResolvedValue(mockBoard);

    render(<AdminOperationsPage />);

    expect(await screen.findByText('Canlı Klinik Operasyon Panosu')).toBeInTheDocument();
    expect(screen.getByText('Koltuk / Tedavi Odası Canlı Doluluk Durumu')).toBeInTheDocument();

    // Verify treatment rooms rendered
    expect(screen.getAllByText('Koltuk 1')[0]).toBeInTheDocument();
    expect(screen.getAllByText('Koltuk 2')[0]).toBeInTheDocument();
    expect(screen.getByText('Koltuk 3')).toBeInTheDocument();

    // Koltuk 1 occupied by Ali Demir (IN_TREATMENT)
    expect(screen.getAllByText('Ali Demir')[0]).toBeInTheDocument();

    // Koltuk 2 occupied by Zeynep Kaya (WAITING)
    expect(screen.getAllByText('Zeynep Kaya')[0]).toBeInTheDocument();

    // Koltuk 3 is Empty (Boş)
    expect(screen.getByText('Boş')).toBeInTheDocument();
  });
});

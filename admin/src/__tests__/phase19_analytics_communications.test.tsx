import { render, screen } from '@testing-library/react';

import { describe, it, expect, vi, beforeEach } from 'vitest';
import { AnalyticsDashboardPage } from '../pages/admin/AnalyticsDashboardPage';
import { CommunicationCenterPage } from '../pages/admin/CommunicationCenterPage';

describe('Phase 19 Analytics & Communications UI', () => {
  beforeEach(() => {
    vi.stubGlobal('localStorage', {
      getItem: vi.fn().mockReturnValue('mock_token'),
    });
  });

  it('renders AnalyticsDashboardPage cleanly', async () => {
    vi.stubGlobal('fetch', vi.fn().mockImplementation((url: string) => {
      if (url.includes('/analytics/summary')) {
        return Promise.resolve({
          ok: true,
          json: () => Promise.resolve({
            clinic_id: 1,
            time_window: 'LAST_30_DAYS',
            start_date: '2026-08-01',
            end_date: '2026-08-31',
            total_appointments: 10,
            completed_appointments: 8,
            cancelled_appointments: 1,
            no_show_appointments: 1,
            completion_rate: 80.0,
            cancellation_rate: 10.0,
            no_show_rate: 10.0,
            new_patients: 3,
            active_patients: 15,
            recalls_due: 5,
            recalls_completed: 4,
            recall_conversion_rate: 80.0,
            lab_jobs_in_progress: 2,
            avg_lab_turnaround_days: 3.5,
            low_stock_items_count: 1,
            expired_lots_count: 0,
            sterilization_success_rate: 100.0,
            waiting_room: {
              avg_waiting_time_minutes: 10.5,
              avg_scheduled_start_delay_minutes: 5.0,
              avg_treatment_duration_minutes: 30.0,
            },
          }),
        });
      }
      if (url.includes('/analytics/doctors')) {
        return Promise.resolve({
          ok: true,
          json: () => Promise.resolve({ doctors: [] }),
        });
      }
      return Promise.reject(new Error('Unknown URL'));
    }));

    render(<AnalyticsDashboardPage />);

    expect(await screen.findByText('Klinik Analitik & Raporlama')).toBeInTheDocument();
    expect(screen.getAllByText('%80')[0]).toBeInTheDocument();
    expect(screen.getByText('10.5 dk')).toBeInTheDocument();

  });

  it('renders CommunicationCenterPage cleanly', async () => {
    vi.stubGlobal('fetch', vi.fn().mockImplementation(() =>
      Promise.resolve({
        ok: true,
        json: () => Promise.resolve([
          {
            id: 1,
            clinic_id: 1,
            patient_id: 10,
            channel: 'EMAIL',
            recipient_masked: 'm***@example.com',
            subject: 'Randevu Hatırlatma',
            body_snapshot: 'Test Mesajı',
            status: 'SENT',
            scheduled_for: '2026-09-03T10:00:00Z',
            quota_consumed: false,
            created_at: '2026-09-03T09:00:00Z',
          },
        ]),
      })
    ));

    render(<CommunicationCenterPage />);

    expect(await screen.findByText('İletişim Merkezi')).toBeInTheDocument();
    expect(screen.getByText('Randevu Hatırlatma')).toBeInTheDocument();
    expect(screen.getByText('SENT')).toBeInTheDocument();
  });
});

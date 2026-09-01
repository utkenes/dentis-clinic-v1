import { describe, it, expect, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import { RescheduleModal } from '../components/appointments/RescheduleModal';
import { CancellationModal } from '../components/appointments/CancellationModal';
import { AuditLogDiffModal } from '../components/audit/AuditLogDiffModal';

vi.mock('../lib/api/axios', () => ({
  default: {
    post: vi.fn().mockResolvedValue({ data: {} }),
    get: vi.fn().mockResolvedValue({ data: [] }),
    delete: vi.fn().mockResolvedValue({ data: {} }),
  },
}));


describe('Phase 16 Production Readiness Components', () => {
  it('renders RescheduleModal correctly', () => {
    render(
      <RescheduleModal
        isOpen={true}
        onClose={() => {}}
        appointmentId={101}
        currentStartDate="2026-09-01T10:00:00Z"
        onSuccess={() => {}}
      />
    );

    expect(screen.getByText(/Randevuyu Yeniden Planla \(#101\)/i)).toBeInTheDocument();
    expect(screen.getByText(/Admin Override Kullan/i)).toBeInTheDocument();
  });

  it('renders CancellationModal with category selection', () => {
    render(
      <CancellationModal
        isOpen={true}
        onClose={() => {}}
        appointmentId={102}
        onSuccess={() => {}}
      />
    );

    expect(screen.getByText(/Randevuyu İptal Et \(#102\)/i)).toBeInTheDocument();
    expect(screen.getByText(/Hasta Talebi/i)).toBeInTheDocument();
  });

  it('renders AuditLogDiffModal with before and after JSON states', () => {
    render(
      <AuditLogDiffModal
        isOpen={true}
        onClose={() => {}}
        actionName="APPOINTMENT_RESCHEDULED"
        oldValues={{ start: '10:00' }}
        newValues={{ start: '14:00' }}
      />
    );

    expect(screen.getByText(/Audit Log Değişiklik Detayı \(APPOINTMENT_RESCHEDULED\)/i)).toBeInTheDocument();
    expect(screen.getByText(/Önceki Durum \(Before State\)/i)).toBeInTheDocument();
  });
});

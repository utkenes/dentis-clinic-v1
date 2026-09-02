import { describe, it, expect, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import { TrialStatusBanner } from '../components/saas/TrialStatusBanner';

import { SuspendedTenantBanner } from '../components/saas/SuspendedTenantBanner';
import { StaffInvitationModal } from '../components/staff/StaffInvitationModal';
import { SubscriptionStatus } from '../types';

vi.mock('../lib/api/axios', () => ({
  default: {
    post: vi.fn().mockResolvedValue({ data: {} }),
    get: vi.fn().mockResolvedValue({ data: [] }),
  },
}));

describe('Phase 17 Commercial Multi-Tenant SaaS Engine Components', () => {
  it('renders TrialStatusBanner during TRIAL status', () => {
    render(<TrialStatusBanner status={SubscriptionStatus.TRIAL} daysRemaining={10} />);
    expect(screen.getByText(/Ücretsiz Deneme Sürümü: Kalan Süre/i)).toBeInTheDocument();
    expect(screen.getByText(/10 Gün/i)).toBeInTheDocument();
  });

  it('renders SuspendedTenantBanner for PAST_DUE and SUSPENDED statuses', () => {
    const { rerender } = render(<SuspendedTenantBanner status={SubscriptionStatus.PAST_DUE} />);
    expect(screen.getByText(/Ödeme Uyarısı \(PAST DUE\)/i)).toBeInTheDocument();

    rerender(<SuspendedTenantBanner status={SubscriptionStatus.SUSPENDED} />);
    expect(screen.getByText(/HESAP ASKIYA ALINDI \(SUSPENDED\)/i)).toBeInTheDocument();
  });

  it('renders StaffInvitationModal correctly', () => {
    render(<StaffInvitationModal isOpen={true} onClose={() => {}} onSuccess={() => {}} />);
    expect(screen.getByText(/Yeni Ekip Üyesi \/ Doktor Davet Et/i)).toBeInTheDocument();
    expect(screen.getByPlaceholderText(/ornek@klinik.com/i)).toBeInTheDocument();
  });
});

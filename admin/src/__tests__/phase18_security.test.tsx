import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { PasswordResetPage } from '../pages/auth/PasswordResetPage';
import { SecuritySettingsPage } from '../pages/admin/SecuritySettingsPage';

describe('Phase 18 Security UX Tests', () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  it('renders PasswordResetPage request form and handles submission', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce({
      ok: true,
      json: async () => ({
        message: 'Eğer sistemde kayıtlı aktif bir hesap mevcutsa şifre sıfırlama talimatları gönderilmiştir.',
        dev_token: 'test_token_123',
      }),
    } as Response);

    render(<PasswordResetPage />);

    expect(screen.getByText('Şifre Sıfırlama')).toBeInTheDocument();
    const emailInput = screen.getByPlaceholderText('ornek@klinik.com');
    fireEvent.change(emailInput, { target: { value: 'user@test.com' } });

    const submitBtn = screen.getByText('Şifre Sıfırlama Bağlantısı Gönder');
    fireEvent.click(submitBtn);

    await waitFor(() => {
      expect(screen.getByText(/Eğer sistemde kayıtlı aktif bir hesap mevcutsa/i)).toBeInTheDocument();
    });
  });

  it('renders SecuritySettingsPage with clinic security statistics and locked users', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce({
      ok: true,
      json: async () => ({
        clinic_id: 1,
        total_users: 5,
        locked_users_count: 1,
        locked_users: [
          {
            id: 10,
            email: 'locked_staff@test.com',
            role: 'STAFF',
            failed_login_count: 5,
            locked_until: new Date(Date.now() + 900000).toISOString(),
            last_failed_login_at: new Date().toISOString(),
          },
        ],
        recent_security_events: [
          {
            id: 101,
            action: 'LOGIN_FAILURE_THRESHOLD_REACHED',
            actor_id: 10,
            created_at: new Date().toISOString(),
          },
        ],
      }),
    } as Response);

    render(<SecuritySettingsPage />);

    await waitFor(() => {
      expect(screen.getByText('Klinik Güvenlik Yönetimi')).toBeInTheDocument();
      expect(screen.getByText('locked_staff@test.com')).toBeInTheDocument();
      expect(screen.getByText('Kilidi Aç')).toBeInTheDocument();
    });
  });
});

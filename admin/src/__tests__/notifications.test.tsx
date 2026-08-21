import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen } from '@testing-library/react';
import { BrowserRouter } from 'react-router-dom';
import { AuthProvider } from '../lib/auth/AuthContext';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { NotificationsPage } from '../features/notifications/NotificationsPage';
import * as api from '../lib/api/notifications';
import { NotificationChannel, NotificationStatus, UserRole } from '../types';

vi.mock('../lib/api/notifications', () => ({
  getAdminNotifications: vi.fn(),
  retryNotification: vi.fn(),
}));

vi.mock('../lib/auth/AuthContext', async (importOriginal) => {
  const actual = await importOriginal<typeof import('../lib/auth/AuthContext')>();
  return {
    ...actual,
    useAuth: () => ({
      role: UserRole.ADMIN,
      isAuthenticated: true,
      isLoading: false,
      user: { id: 1, email: 'admin@clinic.com', role: UserRole.ADMIN },
    }),
  };
});

describe('Admin Notifications Component Suite', () => {
  let queryClient: QueryClient;

  beforeEach(() => {
    vi.clearAllMocks();
    queryClient = new QueryClient({
      defaultOptions: { queries: { retry: false, gcTime: 0 } },
    });
  });

  const renderComponent = () => {
    return render(
      <QueryClientProvider client={queryClient}>
        <AuthProvider>
          <BrowserRouter>
            <NotificationsPage />
          </BrowserRouter>
        </AuthProvider>
      </QueryClientProvider>
    );
  };

  const mockNotifications = [
    {
      id: 101,
      clinic_id: 1,
      user_id: 5,
      appointment_id: 12,
      title: 'Randevu Oluşturuldu',
      body: 'Randevunuz başarıyla oluşturuldu.',
      event_key: 'appointment:12:created',
      is_read: false,
      channel: NotificationChannel.EMAIL,
      status: NotificationStatus.FAILED,
      recipient: 'patient@example.com',
      masked_recipient: 'p*****t@example.com',
      attempt_count: 1,
      failure_reason: 'SMTP gateway timeout',
      created_at: '2026-08-21T10:00:00Z',
    },
    {
      id: 102,
      clinic_id: 1,
      user_id: 5,
      appointment_id: 12,
      title: 'Randevu Oluşturuldu',
      body: 'Randevunuz başarıyla oluşturuldu.',
      event_key: 'appointment:12:created',
      is_read: true,
      channel: NotificationChannel.IN_APP,
      status: NotificationStatus.SENT,
      recipient: null,
      masked_recipient: null,
      attempt_count: 1,
      failure_reason: null,
      created_at: '2026-08-21T10:00:00Z',
    },
  ];

  it('renders notification list with masked recipients and status badges', async () => {
    vi.mocked(api.getAdminNotifications).mockResolvedValue(mockNotifications as any);

    renderComponent();

    expect(screen.getByText('Bildirim Operasyonları')).toBeInTheDocument();

    expect(await screen.findByText('p*****t@example.com')).toBeInTheDocument();
    const failedBadges = await screen.findAllByText(/FAILED/);
    expect(failedBadges.length).toBeGreaterThan(0);
    const sentBadges = await screen.findAllByText(/SENT/);
    expect(sentBadges.length).toBeGreaterThan(0);
  });

  it('renders empty notification state when list is empty', async () => {
    vi.mocked(api.getAdminNotifications).mockResolvedValue([]);

    renderComponent();

    expect(await screen.findByText('Kriterlere uygun bildirim kaydı bulunamadı.')).toBeInTheDocument();
  });
});

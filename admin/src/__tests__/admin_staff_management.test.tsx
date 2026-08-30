import { describe, it, expect, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { AdminStaffPage } from '../features/admin/AdminStaffPage';

vi.mock('../lib/api/adminStaffApi', () => ({
  adminStaffApi: {
    getStaffList: vi.fn().mockResolvedValue([
      {
        id: 1,
        email: 'staff@baldental.com',
        role: 'STAFF',
        is_active: true,
        created_at: '2026-08-01T10:00:00Z',
        updated_at: '2026-08-01T10:00:00Z',
      },
    ]),
  },
}));

describe('AdminStaffPage', () => {
  it('renders staff list with active badge and password reset action', async () => {
    render(
      <MemoryRouter>
        <AdminStaffPage />
      </MemoryRouter>
    );

    expect(screen.getByText('Personel Yönetimi (STAFF)')).toBeInTheDocument();
    expect(screen.getByText('Yeni Personel Tanımla')).toBeInTheDocument();

    const email = await screen.findByText('staff@baldental.com');
    expect(email).toBeInTheDocument();
    expect(screen.getByText('Aktif')).toBeInTheDocument();
    expect(screen.getByText('Şifre Sıfırla')).toBeInTheDocument();
  });
});

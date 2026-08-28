import { describe, it, expect, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import { BrowserRouter } from 'react-router-dom';
import { DoctorSidebar } from '../components/layout/DoctorSidebar';
import { UserRole } from '../types';

vi.mock('../lib/auth/AuthContext', () => ({
  useAuth: () => ({
    user: {
      id: 10,
      email: 'doctor@baldental.com',
      role: UserRole.DOCTOR,
      clinic_id: 1,
      is_active: true,
    },
    role: UserRole.DOCTOR,
    token: 'fake-token',
    isAuthenticated: true,
    isLoading: false,
    login: vi.fn(),
    logout: vi.fn(),
  }),
}));

describe('Doctor Portal Component & Route Guard Suite', () => {
  it('renders DoctorSidebar links correctly', () => {
    render(
      <BrowserRouter>
        <DoctorSidebar />
      </BrowserRouter>
    );

    expect(screen.getAllByText('Doktor Portalı').length).toBeGreaterThan(0);
    expect(screen.getAllByText('Dashboard').length).toBeGreaterThan(0);
    expect(screen.getAllByText('Randevularım').length).toBeGreaterThan(0);
    expect(screen.getAllByText('Takvimim').length).toBeGreaterThan(0);
    expect(screen.getAllByText('İzin Taleplerim').length).toBeGreaterThan(0);
    expect(screen.getAllByText('Profilim').length).toBeGreaterThan(0);
  });
});

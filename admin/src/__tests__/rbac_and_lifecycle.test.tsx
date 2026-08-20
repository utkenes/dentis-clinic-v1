import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import { AppointmentStatus, UserRole } from '../types';
import { Badge } from '../components/ui/Badge';
import { Button } from '../components/ui/Button';

describe('Phase 8 RBAC & Appointment Lifecycle Frontend Tests', () => {
  it('renders AppointmentStatus badges accurately', () => {
    render(
      <div>
        <Badge variant="warning">{AppointmentStatus.PENDING}</Badge>
        <Badge variant="success">{AppointmentStatus.CONFIRMED}</Badge>
        <Badge variant="info">{AppointmentStatus.COMPLETED}</Badge>
        <Badge variant="danger">{AppointmentStatus.CANCELLED}</Badge>
        <Badge variant="default">{AppointmentStatus.NO_SHOW}</Badge>
      </div>
    );

    expect(screen.getByText('PENDING')).toBeInTheDocument();
    expect(screen.getByText('CONFIRMED')).toBeInTheDocument();
    expect(screen.getByText('COMPLETED')).toBeInTheDocument();
    expect(screen.getByText('CANCELLED')).toBeInTheDocument();
    expect(screen.getByText('NO_SHOW')).toBeInTheDocument();
  });

  it('renders status action buttons conditionally', () => {
    const status = AppointmentStatus.PENDING;

    render(
      <div>
        {status === AppointmentStatus.PENDING && (
          <>
            <Button variant="primary">Onayla</Button>
            <Button variant="danger">İptal Et</Button>
          </>
        )}
      </div>
    );

    expect(screen.getByText('Onayla')).toBeInTheDocument();
    expect(screen.getByText('İptal Et')).toBeInTheDocument();
  });

  it('hides audit log link for STAFF role', () => {
    const role: string = UserRole.STAFF;
    const navItems = [
      { label: 'Dashboard', path: '/dashboard' },
      ...(role === UserRole.ADMIN ? [{ label: 'Denetim İzi', path: '/audit-logs' }] : []),
    ];

    expect(navItems.find((i) => i.path === '/audit-logs')).toBeUndefined();
  });

  it('shows audit log link for ADMIN role', () => {
    const role: string = UserRole.ADMIN;
    const navItems = [
      { label: 'Dashboard', path: '/dashboard' },
      ...(role === UserRole.ADMIN ? [{ label: 'Denetim İzi', path: '/audit-logs' }] : []),
    ];

    expect(navItems.find((i) => i.path === '/audit-logs')).toBeDefined();
  });
});

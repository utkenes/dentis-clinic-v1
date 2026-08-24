import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import { BrowserRouter } from 'react-router-dom';
import { Header } from '../components/layout/Header';
import { Sidebar } from '../components/layout/Sidebar';
import { AuthProvider } from '../lib/auth/AuthContext';
import { UserRole } from '../types';

vi.mock('../lib/auth/AuthContext', async (importOriginal) => {
  const actual = await importOriginal<typeof import('../lib/auth/AuthContext')>();
  return {
    ...actual,
    useAuth: () => ({
      role: UserRole.ADMIN,
      user: { id: 1, email: 'admin@clinic.com', role: UserRole.ADMIN },
    }),
  };
});

describe('Responsive Navigation Component Suite', () => {
  it('renders mobile menu button in Header and calls toggle handler', () => {
    const handleToggle = vi.fn();
    render(
      <AuthProvider>
        <Header onToggleMobileMenu={handleToggle} />
      </AuthProvider>
    );

    const toggleButton = screen.getByRole('button', { name: /Menüyü Aç/i });
    expect(toggleButton).toBeInTheDocument();

    fireEvent.click(toggleButton);
    expect(handleToggle).toHaveBeenCalledTimes(1);
  });

  it('renders Sidebar and supports mobile open/close drawer state', () => {
    const handleClose = vi.fn();
    const { container, rerender } = render(
      <AuthProvider>
        <BrowserRouter>
          <Sidebar isMobileOpen={false} onCloseMobile={handleClose} />
        </BrowserRouter>
      </AuthProvider>
    );

    expect(screen.getAllByText('Dentis Panel').length).toBeGreaterThan(0);
    expect(container.querySelector('.bg-gray-900\\/50')).toBeNull();

    rerender(
      <AuthProvider>
        <BrowserRouter>
          <Sidebar isMobileOpen={true} onCloseMobile={handleClose} />
        </BrowserRouter>
      </AuthProvider>
    );

    const backdrop = container.querySelector('.bg-gray-900\\/50');
    expect(backdrop).not.toBeNull();
    if (backdrop) {
      fireEvent.click(backdrop);
      expect(handleClose).toHaveBeenCalledTimes(1);
    }
  });
});

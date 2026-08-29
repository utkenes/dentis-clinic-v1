import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { BrowserRouter } from 'react-router-dom';
import { LoginPage } from '../features/auth/LoginPage';
import { RegisterPage } from '../features/auth/RegisterPage';
import { authApi } from '../lib/api/authApi';
import { UserRole } from '../types';

vi.mock('../lib/auth/AuthContext', () => ({
  useAuth: () => ({
    user: null,
    role: null,
    token: null,
    isAuthenticated: false,
    isLoading: false,
    login: vi.fn(),
    logout: vi.fn(),
    refetchUser: vi.fn(),
  }),
}));

vi.mock('../lib/api/authApi', () => ({
  authApi: {
    login: vi.fn(),
    register: vi.fn(),
    getMe: vi.fn(),
  },
}));

describe('Registration Flow Frontend Unit Tests', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('renders "Kayıt Ol" button on Login screen', () => {
    render(
      <BrowserRouter>
        <LoginPage />
      </BrowserRouter>
    );

    expect(screen.getByText('Kayıt Ol')).toBeInTheDocument();
  });

  it('renders RegisterPage with initial inputs for Patient registration', () => {
    render(
      <BrowserRouter>
        <RegisterPage />
      </BrowserRouter>
    );

    expect(screen.getByLabelText(/^Ad$/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/^Soyad$/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/^E-posta$/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/^Şifre$/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/^Şifre Tekrar$/i)).toBeInTheDocument();

    // Role selection and confidential code inputs must NOT be in public registration
    expect(screen.queryByLabelText(/^Rol$/i)).not.toBeInTheDocument();
    expect(screen.queryByLabelText(/^Yönetici Kayıt Kodu$/i)).not.toBeInTheDocument();
    expect(screen.queryByLabelText(/^Personel Kayıt Kodu$/i)).not.toBeInTheDocument();
  });

  it('validates password mismatch on frontend before submitting', async () => {
    render(
      <BrowserRouter>
        <RegisterPage />
      </BrowserRouter>
    );

    fireEvent.change(screen.getByLabelText(/^Ad$/i), { target: { value: 'Ali' } });
    fireEvent.change(screen.getByLabelText(/^Soyad$/i), { target: { value: 'Yılmaz' } });
    fireEvent.change(screen.getByLabelText(/^E-posta$/i), { target: { value: 'ali@example.com' } });
    fireEvent.change(screen.getByLabelText(/^Şifre$/i), { target: { value: 'Password123!' } });
    fireEvent.change(screen.getByLabelText(/^Şifre Tekrar$/i), { target: { value: 'DifferentPassword123!' } });

    const submitBtn = screen.getByRole('button', { name: /^Kayıt Ol$/i });
    fireEvent.click(submitBtn);

    expect(screen.getByText('Şifreler eşleşmiyor.')).toBeInTheDocument();
    expect(authApi.register).not.toHaveBeenCalled();
  });

  it('submits patient registration successfully', async () => {
    (authApi.register as any).mockResolvedValueOnce({
      id: 1,
      email: 'ali@example.com',
      role: UserRole.PATIENT,
      is_active: true,
      created_at: new Date().toISOString(),
    });

    render(
      <BrowserRouter>
        <RegisterPage />
      </BrowserRouter>
    );

    fireEvent.change(screen.getByLabelText(/^Ad$/i), { target: { value: 'Ali' } });
    fireEvent.change(screen.getByLabelText(/^Soyad$/i), { target: { value: 'Yılmaz' } });
    fireEvent.change(screen.getByLabelText(/^E-posta$/i), { target: { value: 'ali@example.com' } });
    fireEvent.change(screen.getByLabelText(/^Şifre$/i), { target: { value: 'Password123!' } });
    fireEvent.change(screen.getByLabelText(/^Şifre Tekrar$/i), { target: { value: 'Password123!' } });

    const submitBtn = screen.getByRole('button', { name: /^Kayıt Ol$/i });
    fireEvent.click(submitBtn);

    await waitFor(() => {
      expect(authApi.register).toHaveBeenCalledWith({
        first_name: 'Ali',
        last_name: 'Yılmaz',
        email: 'ali@example.com',
        phone: null,
        password: 'Password123!',
        clinic_code: null,
      });
    });
  });

  it('displays backend validation error message on registration failure', async () => {
    (authApi.register as any).mockRejectedValueOnce({
      response: { data: { detail: 'Geçersiz klinik kayıt kodu.' } },
    });

    render(
      <BrowserRouter>
        <RegisterPage />
      </BrowserRouter>
    );

    fireEvent.change(screen.getByLabelText(/^Ad$/i), { target: { value: 'Hasta' } });
    fireEvent.change(screen.getByLabelText(/^Soyad$/i), { target: { value: 'User' } });
    fireEvent.change(screen.getByLabelText(/^E-posta$/i), { target: { value: 'hasta@example.com' } });
    fireEvent.change(screen.getByLabelText(/^Şifre$/i), { target: { value: 'Password123!' } });
    fireEvent.change(screen.getByLabelText(/^Şifre Tekrar$/i), { target: { value: 'Password123!' } });
    fireEvent.change(screen.getByLabelText(/Klinik Kodu/i), { target: { value: 'INVALID_CODE' } });

    const submitBtn = screen.getByRole('button', { name: /^Kayıt Ol$/i });
    fireEvent.click(submitBtn);

    await waitFor(() => {
      expect(screen.getByText('Geçersiz klinik kayıt kodu.')).toBeInTheDocument();
    });
  });
});

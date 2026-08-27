import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Stethoscope, AlertCircle, ArrowLeft } from 'lucide-react';
import { Input } from '../../components/ui/Input';
import { Select } from '../../components/ui/Select';
import { Button } from '../../components/ui/Button';
import { authApi } from '../../lib/api/authApi';
import { UserRole } from '../../types';

export const RegisterPage: React.FC = () => {
  const [firstName, setFirstName] = useState('');
  const [lastName, setLastName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [role, setRole] = useState<UserRole>(UserRole.PATIENT);
  const [clinicCode, setClinicCode] = useState('');
  const [adminRegistrationId, setAdminRegistrationId] = useState('');
  const [staffRegistrationId, setStaffRegistrationId] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const navigate = useNavigate();

  const handleRoleChange = (newRole: UserRole) => {
    setRole(newRole);
    setClinicCode('');
    setAdminRegistrationId('');
    setStaffRegistrationId('');
    setError(null);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);

    if (!firstName.trim() || !lastName.trim() || !email.trim() || !password) {
      setError('Lütfen tüm zorunlu alanları doldurunuz.');
      return;
    }

    if (password !== confirmPassword) {
      setError('Şifreler eşleşmiyor.');
      return;
    }

    if (role === UserRole.ADMIN) {
      if (!clinicCode.trim()) {
        setError('Yönetici kaydı için Klinik Kodu zorunludur.');
        return;
      }
      if (!adminRegistrationId.trim()) {
        setError('Yönetici kaydı için Yönetici Kayıt Kodu zorunludur.');
        return;
      }
    }

    if (role === UserRole.STAFF) {
      if (!clinicCode.trim()) {
        setError('Personel kaydı için Klinik Kodu zorunludur.');
        return;
      }
      if (!staffRegistrationId.trim()) {
        setError('Personel kaydı için Personel Kayıt Kodu zorunludur.');
        return;
      }
    }

    setLoading(true);

    try {
      await authApi.register({
        first_name: firstName,
        last_name: lastName,
        email,
        password,
        role,
        clinic_code: clinicCode.trim() || null,
        admin_registration_id: role === UserRole.ADMIN ? adminRegistrationId.trim() : null,
        staff_registration_id: role === UserRole.STAFF ? staffRegistrationId.trim() : null,
      });

      navigate('/login', {
        state: { message: 'Kayıt başarılı. Giriş yapabilirsiniz.' },
      });
    } catch (err: any) {
      const msg = err.response?.data?.detail || err.message || 'Kayıt yapılırken bir hata oluştu.';
      setError(msg);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-gray-50 flex flex-col justify-center py-12 sm:px-6 lg:px-8">
      <div className="sm:mx-auto sm:w-full sm:max-w-md text-center">
        <div className="inline-flex p-3 bg-sky-600 text-white rounded-2xl shadow-md mb-4">
          <Stethoscope className="w-8 h-8" />
        </div>
        <h2 className="text-3xl font-bold tracking-tight text-gray-900">Kayıt Ol</h2>
        <p className="mt-2 text-sm text-gray-600">Dentis Clinic Platform Katılım Formu</p>
      </div>

      <div className="mt-8 sm:mx-auto sm:w-full sm:max-w-md">
        <div className="bg-white py-8 px-6 shadow-sm border border-gray-200 rounded-2xl sm:px-10">
          {error && (
            <div className="mb-6 p-4 bg-red-50 border border-red-200 rounded-xl flex items-start gap-3 text-red-800 text-sm">
              <AlertCircle className="w-5 h-5 text-red-600 flex-shrink-0 mt-0.5" />
              <span>{error}</span>
            </div>
          )}

          <form className="space-y-4" onSubmit={handleSubmit}>
            <div className="grid grid-cols-2 gap-4">
              <Input
                label="Ad"
                type="text"
                required
                value={firstName}
                onChange={(e) => setFirstName(e.target.value)}
                placeholder="Ali"
              />
              <Input
                label="Soyad"
                type="text"
                required
                value={lastName}
                onChange={(e) => setLastName(e.target.value)}
                placeholder="Yılmaz"
              />
            </div>

            <Input
              label="E-posta"
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="ali.yilmaz@example.com"
            />

            <Input
              label="Şifre"
              type="password"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="••••••••"
            />

            <Input
              label="Şifre Tekrar"
              type="password"
              required
              value={confirmPassword}
              onChange={(e) => setConfirmPassword(e.target.value)}
              placeholder="••••••••"
            />

            <Select
              label="Rol"
              value={role}
              onChange={(e) => handleRoleChange(e.target.value as UserRole)}
              options={[
                { value: UserRole.PATIENT, label: 'Hasta' },
                { value: UserRole.STAFF, label: 'Personel' },
                { value: UserRole.ADMIN, label: 'Yönetici' },
              ]}
            />

            {(role === UserRole.ADMIN || role === UserRole.STAFF) && (
              <Input
                label="Klinik Kodu"
                type="text"
                required
                value={clinicCode}
                onChange={(e) => setClinicCode(e.target.value)}
                placeholder="Örn: DENTIS-BALD-2026"
              />
            )}

            {role === UserRole.ADMIN && (
              <Input
                label="Yönetici Kayıt Kodu"
                type="password"
                required
                value={adminRegistrationId}
                onChange={(e) => setAdminRegistrationId(e.target.value)}
                placeholder="Yönetici kayıt kodunu giriniz"
              />
            )}

            {role === UserRole.STAFF && (
              <Input
                label="Personel Kayıt Kodu"
                type="password"
                required
                value={staffRegistrationId}
                onChange={(e) => setStaffRegistrationId(e.target.value)}
                placeholder="Personel kayıt kodunu giriniz"
              />
            )}

            <div className="pt-2">
              <Button type="submit" className="w-full" isLoading={loading}>
                Kayıt Ol
              </Button>
            </div>
          </form>

          <div className="mt-6 pt-6 border-t border-gray-100 text-center">
            <button
              type="button"
              onClick={() => navigate('/login')}
              className="inline-flex items-center gap-2 text-sm font-medium text-gray-600 hover:text-sky-600 transition-colors"
            >
              <ArrowLeft className="w-4 h-4" />
              Giriş Ekranına Dön
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};

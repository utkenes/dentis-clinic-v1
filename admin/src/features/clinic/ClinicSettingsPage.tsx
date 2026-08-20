import React, { useState, useEffect } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { Save, CheckCircle2, AlertCircle, ShieldAlert } from 'lucide-react';
import { clinicApi } from '../../lib/api/clinicApi';
import { useAuth } from '../../lib/auth/AuthContext';
import { Card } from '../../components/ui/Card';
import { Input } from '../../components/ui/Input';
import { Button } from '../../components/ui/Button';
import { Spinner } from '../../components/ui/Spinner';

export const ClinicSettingsPage: React.FC = () => {
  const { role } = useAuth();
  const isAdmin = role === 'ADMIN';
  const queryClient = useQueryClient();

  const [name, setName] = useState('');
  const [phone, setPhone] = useState('');
  const [email, setEmail] = useState('');
  const [address, setAddress] = useState('');
  const [logoUrl, setLogoUrl] = useState('');
  const [primaryColor, setPrimaryColor] = useState('#0EA5E9');

  const [successMsg, setSuccessMsg] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const { data: clinic, isLoading } = useQuery({
    queryKey: ['clinic'],
    queryFn: () => clinicApi.getClinic(),
  });

  useEffect(() => {
    if (clinic) {
      setName(clinic.name || '');
      setPhone(clinic.phone || '');
      setEmail(clinic.email || '');
      setAddress(clinic.address || '');
      setLogoUrl(clinic.logo_url || '');
      setPrimaryColor(clinic.primary_color || '#0EA5E9');
    }
  }, [clinic]);

  const updateMutation = useMutation({
    mutationFn: () =>
      clinicApi.updateClinic({
        name,
        phone,
        email,
        address,
        logo_url: logoUrl,
        primary_color: primaryColor,
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['clinic'] });
      setSuccessMsg('Klinik bilgileri başarıyla güncellendi.');
      setErrorMsg(null);
    },
    onError: (err: any) => {
      const msg = err.response?.data?.detail || 'Klinik bilgileri güncellenirken hata oluştu.';
      setErrorMsg(msg);
      setSuccessMsg(null);
    },
  });

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!isAdmin) return;
    setSuccessMsg(null);
    setErrorMsg(null);
    updateMutation.mutate();
  };

  if (isLoading) {
    return (
      <div className="flex justify-center py-12">
        <Spinner size="lg" />
      </div>
    );
  }

  return (
    <div className="space-y-6 max-w-4xl">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Klinik Ayarları & Marka</h1>
        <p className="text-gray-500 text-sm mt-1">Klinik profil bilgileri, iletişim detayları ve kurumsal tema rengi.</p>
      </div>

      {!isAdmin && (
        <div className="p-4 bg-amber-50 border border-amber-200 rounded-xl flex items-center gap-3 text-amber-800 text-sm">
          <ShieldAlert className="w-5 h-5 text-amber-600 flex-shrink-0" />
          <span>Sadece ADMIN rolüne sahip yöneticiler klinik profil bilgilerini güncelleyebilir. (Salt Okunur Mod)</span>
        </div>
      )}

      {successMsg && (
        <div className="p-4 bg-emerald-50 border border-emerald-200 rounded-xl flex items-center gap-3 text-emerald-800 text-sm">
          <CheckCircle2 className="w-5 h-5 text-emerald-600 flex-shrink-0" />
          <span>{successMsg}</span>
        </div>
      )}

      {errorMsg && (
        <div className="p-4 bg-red-50 border border-red-200 rounded-xl flex items-center gap-3 text-red-800 text-sm">
          <AlertCircle className="w-5 h-5 text-red-600 flex-shrink-0" />
          <span>{errorMsg}</span>
        </div>
      )}

      <Card title="Klinik Profil Formu" subtitle="Mobil ve web uygulamalarında görüntülenen temel bilgiler.">
        <form onSubmit={handleSubmit} className="space-y-6">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <Input
              label="Klinik Adı"
              value={name}
              onChange={(e) => setName(e.target.value)}
              disabled={!isAdmin}
              required
            />
            <Input
              label="Kullanıcı Dostu Slug"
              value={clinic?.slug || ''}
              disabled
              helperText="Klinik uzantısı değiştirilemez."
            />
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <Input
              label="Telefon"
              value={phone}
              onChange={(e) => setPhone(e.target.value)}
              disabled={!isAdmin}
              placeholder="+90 212 555 0199"
            />
            <Input
              label="E-Posta"
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              disabled={!isAdmin}
              placeholder="info@baldental.com"
            />
          </div>

          <div className="w-full">
            <label className="block text-sm font-medium text-gray-700 mb-1">Adres</label>
            <textarea
              rows={3}
              className="w-full px-3 py-2 border border-gray-300 rounded-lg shadow-sm text-sm focus:outline-none focus:ring-2 focus:ring-sky-500 focus:border-sky-500 disabled:bg-gray-100 disabled:cursor-not-allowed"
              value={address}
              onChange={(e) => setAddress(e.target.value)}
              disabled={!isAdmin}
              placeholder="Atatürk Cad. No:142 Kadıköy, İstanbul"
            />
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <Input
              label="Logo Görsel URL"
              value={logoUrl}
              onChange={(e) => setLogoUrl(e.target.value)}
              disabled={!isAdmin}
              placeholder="https://..."
            />
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Ana Marka Rengi</label>
              <div className="flex items-center gap-3">
                <input
                  type="color"
                  className="w-10 h-10 border border-gray-300 rounded-lg cursor-pointer disabled:cursor-not-allowed"
                  value={primaryColor}
                  onChange={(e) => setPrimaryColor(e.target.value)}
                  disabled={!isAdmin}
                />
                <span className="text-sm font-mono text-gray-700 uppercase">{primaryColor}</span>
              </div>
            </div>
          </div>

          {isAdmin && (
            <div className="pt-4 border-t border-gray-100 flex justify-end">
              <Button type="submit" isLoading={updateMutation.isPending}>
                <Save className="w-4 h-4 mr-1.5" /> Değişiklikleri Kaydet
              </Button>
            </div>
          )}
        </form>
      </Card>
    </div>
  );
};

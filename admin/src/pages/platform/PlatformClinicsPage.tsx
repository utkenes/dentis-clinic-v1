import React, { useState, useEffect } from 'react';
import { Building2 } from 'lucide-react';
import api from '../../lib/api/axios';

import { PlatformClinicItem, SubscriptionStatus } from '../../types';

export const PlatformClinicsPage: React.FC = () => {
  const [clinics, setClinics] = useState<PlatformClinicItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchClinics = async () => {
    try {
      setLoading(true);
      const res = await api.get<{ items: PlatformClinicItem[] }>('/platform/clinics');
      setClinics(res.data.items);
    } catch (err: any) {
      setError('Platform klinik verileri yüklenemedi (Platform Admin yetkisi gereklidir).');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchClinics();
  }, []);

  const handleToggleStatus = async (clinicId: number, currentStatus: SubscriptionStatus) => {
    const newStatus = currentStatus === SubscriptionStatus.SUSPENDED ? 'ACTIVE' : 'SUSPENDED';
    if (!window.confirm(`Klinik durumunu '${newStatus}' olarak değiştirmek istediğinize emin misiniz?`)) return;

    try {
      await api.post(`/platform/clinics/${clinicId}/status`, {
        new_status: newStatus,
        reason: 'Platform Admin müdahalesi',
      });
      fetchClinics();
    } catch (err: any) {
      alert('Klinik durumu güncellenemedi.');
    }
  };

  return (
    <div className="p-6 space-y-6 max-w-7xl mx-auto">
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-xl font-bold text-slate-900 flex items-center gap-2">
            <Building2 className="w-6 h-6 text-sky-600" />
            <span>Platform Kiracı (Tenant) Yönetimi</span>
          </h1>
          <p className="text-xs text-slate-500 mt-1">
            Sistemdeki tüm klinik kiracılarını izleyin, abonelik durumlarını askıya alın veya aktifleştirin.
          </p>
        </div>
      </div>

      {error && (
        <div className="p-4 rounded-2xl bg-red-50 border border-red-200 text-red-700 text-sm">
          {error}
        </div>
      )}

      <div className="bg-white rounded-3xl border border-slate-200/80 shadow-sm overflow-hidden">
        {loading ? (
          <div className="p-8 text-center text-sm text-slate-400">Yükleniyor...</div>
        ) : (
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 border-b border-slate-100 text-slate-500 font-semibold uppercase tracking-wider">
              <tr>
                <th className="p-4">Klinik Adı / Slug</th>
                <th className="p-4">İletişim</th>
                <th className="p-4">Abonelik Durumu</th>
                <th className="p-4">Plan</th>
                <th className="p-4">Kullanıcı Sayısı</th>
                <th className="p-4">Kayıt Tarihi</th>
                <th className="p-4 text-right">İşlemler</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {clinics.map((c) => (
                <tr key={c.id} className="hover:bg-slate-50/60 transition-colors">
                  <td className="p-4 font-semibold text-slate-800">
                    <div>{c.name}</div>
                    <div className="text-[10px] text-slate-400">slug: {c.slug}</div>
                  </td>
                  <td className="p-4 text-slate-600">
                    <div>{c.email || '-'}</div>
                    <div className="text-[10px] text-slate-400">{c.phone || '-'}</div>
                  </td>
                  <td className="p-4">
                    <span
                      className={`px-2.5 py-1 rounded-lg text-[11px] font-semibold ${
                        c.subscription_status === SubscriptionStatus.ACTIVE
                          ? 'bg-emerald-100 text-emerald-800'
                          : c.subscription_status === SubscriptionStatus.SUSPENDED
                          ? 'bg-red-100 text-red-800'
                          : 'bg-amber-100 text-amber-800'
                      }`}
                    >
                      {c.subscription_status}
                    </span>
                  </td>
                  <td className="p-4 font-medium text-slate-700">{c.plan_code}</td>
                  <td className="p-4 text-slate-700">{c.user_count} Kullanıcı</td>
                  <td className="p-4 text-slate-400">{new Date(c.created_at).toLocaleDateString('tr-TR')}</td>
                  <td className="p-4 text-right">
                    <button
                      onClick={() => handleToggleStatus(c.id, c.subscription_status)}
                      className={`px-3 py-1.5 rounded-lg text-xs font-medium transition-colors ${
                        c.subscription_status === SubscriptionStatus.SUSPENDED
                          ? 'bg-emerald-600 text-white hover:bg-emerald-700'
                          : 'bg-red-50 text-red-700 hover:bg-red-100'
                      }`}
                    >
                      {c.subscription_status === SubscriptionStatus.SUSPENDED ? 'Aktifleştir' : 'Askıya Al'}
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
};

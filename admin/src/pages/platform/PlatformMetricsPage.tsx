import React, { useState, useEffect } from 'react';
import { BarChart3, Building, Users, Calendar, ShieldCheck, Activity } from 'lucide-react';
import api from '../../lib/api/axios';
import { PlatformMetric } from '../../types';

export const PlatformMetricsPage: React.FC = () => {
  const [metrics, setMetrics] = useState<PlatformMetric | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const fetchMetrics = async () => {
      try {
        setLoading(true);
        const res = await api.get<PlatformMetric>('/platform/metrics');
        setMetrics(res.data);
      } catch (err: any) {
        setError('Platform metrikleri yüklenemedi (Platform Admin yetkisi gereklidir).');
      } finally {
        setLoading(false);
      }
    };
    fetchMetrics();
  }, []);

  if (loading) {
    return <div className="p-8 text-center text-sm text-slate-400">SaaS metrikleri hesaplanıyor...</div>;
  }

  return (
    <div className="p-6 space-y-6 max-w-7xl mx-auto">
      <div>
        <h1 className="text-xl font-bold text-slate-900 flex items-center gap-2">
          <BarChart3 className="w-6 h-6 text-sky-600" />
          <span>SaaS Toplu Metrikler Dashboard</span>
        </h1>
        <p className="text-xs text-slate-500 mt-1">
          Tüm kiracılar genelindeki toplam büyüme, aktif abonelikler ve kullanım hacmi (Hasta detayına erişilmez).
        </p>
      </div>

      {error && (
        <div className="p-4 rounded-2xl bg-red-50 border border-red-200 text-red-700 text-sm">
          {error}
        </div>
      )}

      {metrics && (
        <div className="space-y-6">
          {/* KPI Cards */}
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
            <div className="bg-white p-5 rounded-3xl border border-slate-200/80 shadow-sm flex items-center gap-4">
              <div className="p-3 bg-sky-50 rounded-2xl text-sky-600">
                <Building className="w-6 h-6" />
              </div>
              <div>
                <div className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Toplam Klinik</div>
                <div className="text-2xl font-bold text-slate-900 mt-0.5">{metrics.total_clinics}</div>
              </div>
            </div>

            <div className="bg-white p-5 rounded-3xl border border-slate-200/80 shadow-sm flex items-center gap-4">
              <div className="p-3 bg-emerald-50 rounded-2xl text-emerald-600">
                <ShieldCheck className="w-6 h-6" />
              </div>
              <div>
                <div className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Aktif Aboneler</div>
                <div className="text-2xl font-bold text-slate-900 mt-0.5">{metrics.active_clinics}</div>
              </div>
            </div>

            <div className="bg-white p-5 rounded-3xl border border-slate-200/80 shadow-sm flex items-center gap-4">
              <div className="p-3 bg-indigo-50 rounded-2xl text-indigo-600">
                <Users className="w-6 h-6" />
              </div>
              <div>
                <div className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Aktif Kullanıcılar</div>
                <div className="text-2xl font-bold text-slate-900 mt-0.5">{metrics.total_active_users}</div>
              </div>
            </div>

            <div className="bg-white p-5 rounded-3xl border border-slate-200/80 shadow-sm flex items-center gap-4">
              <div className="p-3 bg-amber-50 rounded-2xl text-amber-600">
                <Calendar className="w-6 h-6" />
              </div>
              <div>
                <div className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Toplam Randevular</div>
                <div className="text-2xl font-bold text-slate-900 mt-0.5">{metrics.total_appointments}</div>
              </div>
            </div>
          </div>

          {/* Plan Distribution */}
          <div className="bg-white p-6 rounded-3xl border border-slate-200/80 shadow-sm space-y-4">
            <h3 className="text-sm font-bold text-slate-800 flex items-center gap-2">
              <Activity className="w-4 h-4 text-sky-600" />
              <span>Abonelik Paket Dağılımı</span>
            </h3>

            <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
              {Object.entries(metrics.plan_distribution).map(([code, count]) => (
                <div key={code} className="p-4 bg-slate-50 rounded-2xl border border-slate-100">
                  <div className="text-xs font-semibold text-slate-500">{code}</div>
                  <div className="text-xl font-bold text-slate-800 mt-1">{count} Klinik</div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

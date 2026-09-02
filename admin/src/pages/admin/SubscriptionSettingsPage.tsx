import React, { useState, useEffect } from 'react';
import { CreditCard, Sparkles, Check, AlertCircle } from 'lucide-react';
import api from '../../lib/api/axios';
import { EntitlementsOverview, SubscriptionPlan } from '../../types';


export const SubscriptionSettingsPage: React.FC = () => {
  const [overview, setOverview] = useState<EntitlementsOverview | null>(null);
  const [plans, setPlans] = useState<SubscriptionPlan[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [changingPlan, setChangingPlan] = useState(false);

  const fetchData = async () => {
    try {
      setLoading(true);
      const [resEnt, resPlans] = await Promise.all([
        api.get<EntitlementsOverview>('/admin/subscription/entitlements'),
        api.get<SubscriptionPlan[]>('/admin/subscription/plans'),
      ]);
      setOverview(resEnt.data);
      setPlans(resPlans.data);
    } catch (err: any) {
      setError('Abonelik verileri yüklenemedi.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, []);

  const handleChangePlan = async (targetCode: string) => {
    if (!window.confirm(`Abonelik paketinizi '${targetCode}' olarak değiştirmek istediğinize emin misiniz?`)) return;

    setChangingPlan(true);
    setError(null);

    try {
      const res = await api.post<EntitlementsOverview>('/admin/subscription/change-plan', {
        target_plan_code: targetCode,
        billing_cycle: 'MONTHLY',
      });
      setOverview(res.data);
      alert('Abonelik paketiniz başarıyla güncellendi.');
    } catch (err: any) {
      const msg = err.response?.data?.message || err.response?.data?.detail || 'Plan değişikliği başarısız.';
      setError(msg);
    } finally {
      setChangingPlan(false);
    }
  };

  const handleCancelSubscription = async () => {
    if (!window.confirm('Aboneliğinizi iptal etmek istediğinize emin misiniz? 90 günlük saklama süresi başlatılacaktır.')) return;

    try {
      await api.post('/admin/subscription/cancel', { cancellation_reason: 'Kullanıcı talebi' });
      fetchData();
      alert('Aboneliğiniz iptal edildi.');
    } catch (err: any) {
      alert('İptal işlemi başarısız.');
    }
  };

  if (loading) {
    return <div className="p-8 text-center text-sm text-slate-400">Abonelik detayları yükleniyor...</div>;
  }

  return (
    <div className="p-6 space-y-6 max-w-6xl mx-auto">
      {/* Page Header */}
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-xl font-bold text-slate-900 flex items-center gap-2">
            <CreditCard className="w-6 h-6 text-sky-600" />
            <span>Abonelik & Paket Yönetimi</span>
          </h1>
          <p className="text-xs text-slate-500 mt-1">
            Klinik abonelik durumunuzu, plan limitlerinizi ve modül yetkilerinizi yönetin.
          </p>
        </div>

        <div className="flex items-center gap-2">
          <span className="text-xs font-semibold px-3 py-1.5 rounded-xl bg-amber-100 text-amber-800 border border-amber-200 flex items-center gap-1">
            <Sparkles className="w-3.5 h-3.5 text-amber-600" />
            <span>SIMULATED BILLING (MOCK PROVIDER)</span>
          </span>
        </div>
      </div>

      {error && (
        <div className="p-4 rounded-2xl bg-red-50 border border-red-200 text-red-700 text-sm flex items-center gap-2">
          <AlertCircle className="w-5 h-5 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* Current Plan Overview Card */}
      {overview && (
        <div className="bg-white rounded-3xl p-6 border border-slate-200/80 shadow-sm grid grid-cols-1 md:grid-cols-3 gap-6">
          <div className="space-y-2 border-r border-slate-100 pr-6">
            <div className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Mevcut Abonelik Paketi</div>
            <div className="text-2xl font-bold text-slate-900">{overview.plan_name}</div>
            <div className="flex items-center gap-2">
              <span className="px-2.5 py-0.5 text-xs font-semibold rounded-lg bg-sky-100 text-sky-800">
                {overview.status}
              </span>
              <span className="text-xs text-slate-500">Dönem: {overview.billing_cycle}</span>
            </div>
            <div className="text-xs text-slate-400 pt-2">
              Yenilenme Tarihi: {new Date(overview.current_period_end).toLocaleDateString('tr-TR')}
            </div>
          </div>

          {/* Quotas */}
          <div className="space-y-3 col-span-2">
            <div className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Kullanım Kotaları & Limitler</div>
            <div className="grid grid-cols-2 md:grid-cols-3 gap-3">
              {Object.entries(overview.quotas).map(([qKey, qVal]) => (
                <div key={qKey} className="p-3 bg-slate-50 rounded-2xl border border-slate-100">
                  <div className="text-[11px] font-semibold text-slate-500 uppercase tracking-wider">{qKey}</div>
                  <div className="text-lg font-bold text-slate-800 mt-1">
                    {qVal.limit_value === -1 ? `${qVal.current_value} / Sınırsız` : `${qVal.current_value} / ${qVal.limit_value}`}
                  </div>
                  {qVal.limit_value !== -1 && (
                    <div className="w-full bg-slate-200 rounded-full h-1.5 mt-2">
                      <div
                        className={`h-1.5 rounded-full ${qVal.usage_percentage >= 90 ? 'bg-red-500' : 'bg-sky-500'}`}
                        style={{ width: `${qVal.usage_percentage}%` }}
                      />
                    </div>
                  )}
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Available Plans Comparison */}
      <div className="space-y-4">
        <h2 className="text-base font-bold text-slate-800">Mevcut Abonelik Planları</h2>

        <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
          {plans.map((plan) => {
            const isCurrent = overview?.plan_code === plan.code;
            return (
              <div
                key={plan.id}
                className={`bg-white rounded-3xl p-5 border transition-all flex flex-col justify-between ${
                  isCurrent ? 'border-sky-500 ring-2 ring-sky-500/20 shadow-md' : 'border-slate-200/80 hover:border-slate-300'
                }`}
              >
                <div>
                  <div className="flex justify-between items-center">
                    <span className="text-sm font-bold text-slate-800">{plan.name}</span>
                    {isCurrent && (
                      <span className="px-2 py-0.5 text-[10px] font-semibold rounded-md bg-sky-100 text-sky-800">
                        Aktif Plan
                      </span>
                    )}
                  </div>
                  <div className="text-xs text-slate-400 mt-1 min-h-[32px]">{plan.description}</div>

                  <div className="my-4">
                    <span className="text-2xl font-bold text-slate-900">{plan.monthly_price} ₺</span>
                    <span className="text-xs text-slate-400"> / ay</span>
                  </div>

                  {/* Feature list */}
                  <div className="space-y-1.5 pt-2 border-t border-slate-100 text-xs">
                    {plan.features.map((f) => (
                      <div key={f.feature_key} className="flex items-center gap-1.5">
                        {f.is_enabled ? (
                          <Check className="w-3.5 h-3.5 text-emerald-500 shrink-0" />
                        ) : (
                          <XIcon className="w-3.5 h-3.5 text-slate-300 shrink-0" />
                        )}
                        <span className={f.is_enabled ? 'text-slate-700 font-medium' : 'text-slate-400 line-through'}>
                          {f.feature_key}
                        </span>
                      </div>
                    ))}
                  </div>
                </div>

                <div className="pt-6">
                  <button
                    onClick={() => handleChangePlan(plan.code)}
                    disabled={isCurrent || changingPlan}
                    className={`w-full py-2 text-xs font-semibold rounded-xl transition-all ${
                      isCurrent
                        ? 'bg-slate-100 text-slate-400 cursor-default'
                        : 'bg-sky-600 text-white hover:bg-sky-700 shadow-sm'
                    }`}
                  >
                    {isCurrent ? 'Aktif Planınız' : 'Bu Plana Geç'}
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* Danger Zone: Cancel Subscription */}
      <div className="p-5 bg-red-50/50 rounded-2xl border border-red-200/60 flex items-center justify-between">
        <div>
          <h3 className="text-xs font-bold text-red-900 uppercase tracking-wider">Aboneliği Sonlandır</h3>
          <p className="text-xs text-red-700 mt-0.5">
            Aboneliğinizi iptal ettiğinizde 90 günlük yasal veri saklama süresi başlatılır. Sağlık verileriniz silinmez.
          </p>
        </div>
        <button
          onClick={handleCancelSubscription}
          className="px-4 py-2 text-xs font-semibold text-white bg-red-600 hover:bg-red-700 rounded-xl shadow-sm transition-colors shrink-0"
        >
          Aboneliği İptal Et
        </button>
      </div>
    </div>
  );
};

const XIcon: React.FC<{ className?: string }> = ({ className }) => (
  <svg className={className} fill="none" viewBox="0 0 24 24" stroke="currentColor">
    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="6 18L18 6M6 6l12 12" />
  </svg>
);

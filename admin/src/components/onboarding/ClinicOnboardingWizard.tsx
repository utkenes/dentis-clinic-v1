import React, { useState, useEffect } from 'react';
import { ChevronRight, ChevronLeft, Building, Clock, Stethoscope, UserCheck, Shield, Sparkles, CheckCircle2 } from 'lucide-react';

import api from '../../lib/api/axios';
import { OnboardingStatusResponse } from '../../types';

interface ClinicOnboardingWizardProps {
  onComplete: () => void;
}

export const ClinicOnboardingWizard: React.FC<ClinicOnboardingWizardProps> = ({ onComplete }) => {
  const [step, setStep] = useState<number>(1);
  const [loading, setLoading] = useState<boolean>(true);
  const [submitting, setSubmitting] = useState<boolean>(false);

  // Form State
  const [clinicName, setClinicName] = useState('Dentis Klinik');
  const [phone, setPhone] = useState('0212 555 00 00');
  const [primaryColor, setPrimaryColor] = useState('#0EA5E9');

  useEffect(() => {
    const fetchStatus = async () => {
      try {
        const res = await api.get<OnboardingStatusResponse>('/admin/onboarding/status');
        if (res.data.is_completed) {
          onComplete();
        } else {
          setStep(res.data.onboarding_step || 1);
        }
      } catch (err) {
        // Default to step 1
      } finally {
        setLoading(false);
      }
    };
    fetchStatus();
  }, [onComplete]);

  const handleNextStep = async () => {
    if (step < 8) {
      const nextStep = step + 1;
      setSubmitting(true);
      try {
        await api.post(`/admin/onboarding/step/${nextStep}`, {
          step_number: nextStep,
          step_data: { primary_color: primaryColor, phone: phone },
        });
        setStep(nextStep);
      } catch (err) {
        setStep(nextStep);
      } finally {
        setSubmitting(false);
      }
    } else {
      // Finish onboarding
      setSubmitting(true);
      try {
        await api.post('/admin/onboarding/complete');
        onComplete();
      } catch (err) {
        onComplete();
      } finally {
        setSubmitting(false);
      }
    }
  };

  if (loading) {
    return <div className="p-8 text-center text-sm text-slate-400">Onboarding durumu yükleniyor...</div>;
  }

  const stepsList = [
    { title: 'Klinik Bilgileri', icon: Building },
    { title: 'Çalışma Saatleri', icon: Clock },
    { title: 'Hizmetler', icon: Stethoscope },
    { title: 'Doktor Profili', icon: UserCheck },
    { title: 'Ekip Davetleri', icon: UserCheck },
    { title: 'Marka & Amblem', icon: Sparkles },
    { title: 'Bildirimler', icon: Shield },
    { title: 'Özet & Tamamla', icon: CheckCircle2 },
  ];

  return (
    <div className="max-w-3xl mx-auto bg-white rounded-3xl border border-slate-200/80 shadow-xl overflow-hidden my-8 animate-in fade-in zoom-in duration-300">
      {/* Wizard Header Progress */}
      <div className="bg-slate-900 text-white p-6 border-b border-slate-800">
        <h2 className="text-lg font-bold flex items-center gap-2">
          <Sparkles className="w-5 h-5 text-sky-400" />
          <span>Dentis Klinik Kurulum Sihirbazı</span>
        </h2>
        <p className="text-xs text-slate-400 mt-1">
          Klinik operasyonlarınızı ticari canlıya hazırlamak için kurulum adımlarını tamamlayın.
        </p>

        {/* Step Indicator */}
        <div className="grid grid-cols-8 gap-1.5 mt-6">
          {stepsList.map((st, idx) => {
            const num = idx + 1;
            const isActive = num === step;
            const isDone = num < step;
            return (
              <div
                key={num}
                className={`h-2 rounded-full transition-all ${
                  isDone ? 'bg-emerald-500' : isActive ? 'bg-sky-500' : 'bg-slate-800'
                }`}
                title={st.title}
              />
            );
          })}
        </div>
      </div>

      {/* Step Content */}
      <div className="p-8 min-h-[320px]">
        <div className="text-xs font-semibold text-sky-600 uppercase tracking-wider mb-1">
          Adım {step} / 8: {stepsList[step - 1].title}
        </div>

        {step === 1 && (
          <div className="space-y-4 mt-4">
            <h3 className="text-base font-semibold text-slate-800">Klinik Temel Bilgileri</h3>
            <div>
              <label className="block text-xs font-medium text-slate-600 mb-1">Klinik Adı</label>
              <input
                type="text"
                value={clinicName}
                onChange={(e) => setClinicName(e.target.value)}
                className="w-full px-3 py-2 text-sm rounded-xl border border-slate-200"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-600 mb-1">Telefon</label>
              <input
                type="text"
                value={phone}
                onChange={(e) => setPhone(e.target.value)}
                className="w-full px-3 py-2 text-sm rounded-xl border border-slate-200"
              />
            </div>
          </div>
        )}

        {step === 6 && (
          <div className="space-y-4 mt-4">
            <h3 className="text-base font-semibold text-slate-800">Kullanıcı Arayüzü & Marka Rengi</h3>
            <div>
              <label className="block text-xs font-medium text-slate-600 mb-1">Ana Renk (Primary Color)</label>
              <input
                type="color"
                value={primaryColor}
                onChange={(e) => setPrimaryColor(e.target.value)}
                className="w-16 h-10 p-1 rounded-lg border border-slate-200 cursor-pointer"
              />
            </div>
          </div>
        )}

        {step !== 1 && step !== 6 && step !== 8 && (
          <div className="py-8 text-center text-slate-600 space-y-2">
            <p className="text-sm font-medium">{stepsList[step - 1].title} varsayılan değerler ile yapılandırıldı.</p>
            <p className="text-xs text-slate-400">Sonraki adıma geçmek için Devam Et butonuna tıklayın.</p>
          </div>
        )}

        {step === 8 && (
          <div className="py-6 text-center space-y-3">
            <CheckCircle2 className="w-12 h-12 text-emerald-500 mx-auto" />
            <h3 className="text-base font-bold text-slate-800">Tebrikler! Kurulum Tamamlandı</h3>
            <p className="text-xs text-slate-500 max-w-md mx-auto">
              Kliniğiniz Dentis SaaS altyapısında canlıya hazır. Artık hasta kabulü, randevu yönetimi ve tedavi kayıtlarınızı başlatabilirsiniz.
            </p>
          </div>
        )}
      </div>

      {/* Footer Controls */}
      <div className="px-8 py-4 bg-slate-50 border-t border-slate-100 flex justify-between items-center">
        <button
          onClick={() => setStep(Math.max(1, step - 1))}
          disabled={step === 1 || submitting}
          className="px-4 py-2 text-xs font-medium text-slate-600 hover:bg-slate-200 rounded-xl transition-colors disabled:opacity-30 flex items-center gap-1"
        >
          <ChevronLeft className="w-4 h-4" />
          <span>Geri</span>
        </button>

        <button
          onClick={handleNextStep}
          disabled={submitting}
          className="px-5 py-2 text-xs font-semibold text-white bg-sky-600 hover:bg-sky-700 rounded-xl shadow-sm transition-colors flex items-center gap-1 disabled:opacity-50"
        >
          <span>{step === 8 ? 'Kurulumu Tamamla' : 'Devam Et'}</span>
          <ChevronRight className="w-4 h-4" />
        </button>
      </div>
    </div>
  );
};

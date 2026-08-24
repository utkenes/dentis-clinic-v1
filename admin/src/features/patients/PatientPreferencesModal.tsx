import React, { useState, useEffect } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { Mail, MessageSquare, Smartphone, Bell, CheckCircle2, AlertCircle, Info } from 'lucide-react';
import { patientsApi } from '../../lib/api/patientsApi';
import { Patient } from '../../types';
import { Modal } from '../../components/ui/Modal';
import { Button } from '../../components/ui/Button';
import { Spinner } from '../../components/ui/Spinner';

export interface PatientPreferencesModalProps {
  patient: Patient | null;
  isOpen: boolean;
  onClose: () => void;
}

export const PatientPreferencesModal: React.FC<PatientPreferencesModalProps> = ({
  patient,
  isOpen,
  onClose,
}) => {
  const queryClient = useQueryClient();
  const [emailEnabled, setEmailEnabled] = useState(true);
  const [smsEnabled, setSmsEnabled] = useState(true);
  const [inAppEnabled, setInAppEnabled] = useState(true);
  const [remindersEnabled, setRemindersEnabled] = useState(true);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const { data: preferences, isLoading, isError, error } = useQuery({
    queryKey: ['patient-preferences', patient?.id],
    queryFn: () => (patient ? patientsApi.getPatientPreferences(patient.id) : null),
    enabled: !!patient && isOpen,
  });

  useEffect(() => {
    if (preferences) {
      setEmailEnabled(preferences.email_enabled);
      setSmsEnabled(preferences.sms_enabled);
      setInAppEnabled(preferences.in_app_enabled);
      setRemindersEnabled(preferences.appointment_reminders_enabled);
    }
  }, [preferences]);

  const updateMutation = useMutation({
    mutationFn: () => {
      if (!patient) throw new Error('Hasta seçilmedi');
      return patientsApi.updatePatientPreferences(patient.id, {
        email_enabled: emailEnabled,
        sms_enabled: smsEnabled,
        in_app_enabled: inAppEnabled,
        appointment_reminders_enabled: remindersEnabled,
      });
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['patient-preferences', patient?.id] });
      setSuccessMsg('Hasta iletişim tercihleri başarıyla güncellendi.');
      setErrorMsg(null);
    },
    onError: (err: any) => {
      const msg = err.response?.data?.detail || 'Tercihler güncellenirken hata oluştu.';
      setErrorMsg(msg);
      setSuccessMsg(null);
    },
  });

  if (!patient) return null;

  const handleSave = (e: React.FormEvent) => {
    e.preventDefault();
    setSuccessMsg(null);
    setErrorMsg(null);
    updateMutation.mutate();
  };

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title={`İletişim Tercihleri: ${patient.first_name} ${patient.last_name}`}
      maxWidth="lg"
    >
      <form onSubmit={handleSave} className="space-y-5">
        <div className="p-3 bg-sky-50 border border-sky-100 rounded-xl flex items-start gap-2.5 text-sky-900 text-xs">
          <Info className="w-4 h-4 text-sky-600 flex-shrink-0 mt-0.5" />
          <span>
            Kanal tercihlerini kapatmak yalnızca bildirim teslimat seçimini filtreler. Sistem olayları ve audit kayıtları arka planda üretilmeye devam eder.
          </span>
        </div>

        {successMsg && (
          <div className="p-3 bg-emerald-50 border border-emerald-200 text-emerald-800 text-xs rounded-xl flex items-center gap-2">
            <CheckCircle2 className="w-4 h-4 text-emerald-600 flex-shrink-0" />
            <span>{successMsg}</span>
          </div>
        )}

        {errorMsg && (
          <div className="p-3 bg-red-50 border border-red-200 text-red-800 text-xs rounded-xl flex items-center gap-2">
            <AlertCircle className="w-4 h-4 text-red-600 flex-shrink-0" />
            <span>{errorMsg}</span>
          </div>
        )}

        {isLoading ? (
          <div className="py-8 text-center">
            <Spinner />
            <p className="text-xs text-gray-500 mt-2">Tercihler yükleniyor...</p>
          </div>
        ) : isError ? (
          <div className="p-4 bg-red-50 text-red-700 text-xs rounded-xl">
            {(error as any)?.message || 'Tercihler yüklenemedi.'}
          </div>
        ) : (
          <div className="space-y-3">
            {/* EMAIL */}
            <label className="flex items-center justify-between p-3.5 border rounded-xl bg-white hover:bg-gray-50 transition-colors cursor-pointer border-gray-200">
              <div className="flex items-center gap-3">
                <div className="p-2 bg-sky-50 text-sky-600 rounded-lg">
                  <Mail className="w-4 h-4" />
                </div>
                <div>
                  <p className="text-sm font-semibold text-gray-900">E-Posta Bildirimleri (EMAIL)</p>
                  <p className="text-xs text-gray-500">E-posta kanalı üzerinden bilgilendirme iletileri gönderilir.</p>
                </div>
              </div>
              <input
                type="checkbox"
                checked={emailEnabled}
                onChange={(e) => setEmailEnabled(e.target.checked)}
                className="w-4 h-4 text-sky-600 rounded border-gray-300 focus:ring-sky-500 cursor-pointer"
              />
            </label>

            {/* SMS */}
            <label className="flex items-center justify-between p-3.5 border rounded-xl bg-white hover:bg-gray-50 transition-colors cursor-pointer border-gray-200">
              <div className="flex items-center gap-3">
                <div className="p-2 bg-purple-50 text-purple-600 rounded-lg">
                  <Smartphone className="w-4 h-4" />
                </div>
                <div>
                  <p className="text-sm font-semibold text-gray-900">Kısa Mesaj (SMS)</p>
                  <p className="text-xs text-gray-500">Telefon numarasına SMS ile bildirim iletilir.</p>
                </div>
              </div>
              <input
                type="checkbox"
                checked={smsEnabled}
                onChange={(e) => setSmsEnabled(e.target.checked)}
                className="w-4 h-4 text-purple-600 rounded border-gray-300 focus:ring-purple-500 cursor-pointer"
              />
            </label>

            {/* IN_APP */}
            <label className="flex items-center justify-between p-3.5 border rounded-xl bg-white hover:bg-gray-50 transition-colors cursor-pointer border-gray-200">
              <div className="flex items-center gap-3">
                <div className="p-2 bg-emerald-50 text-emerald-600 rounded-lg">
                  <MessageSquare className="w-4 h-4" />
                </div>
                <div>
                  <p className="text-sm font-semibold text-gray-900">Uygulama İçi (IN_APP)</p>
                  <p className="text-xs text-gray-500">Hasta mobil/web bildirim kutusunda görüntülenir.</p>
                </div>
              </div>
              <input
                type="checkbox"
                checked={inAppEnabled}
                onChange={(e) => setInAppEnabled(e.target.checked)}
                className="w-4 h-4 text-emerald-600 rounded border-gray-300 focus:ring-emerald-500 cursor-pointer"
              />
            </label>

            {/* APPOINTMENT REMINDERS */}
            <label className="flex items-center justify-between p-3.5 border rounded-xl bg-white hover:bg-gray-50 transition-colors cursor-pointer border-gray-200">
              <div className="flex items-center gap-3">
                <div className="p-2 bg-amber-50 text-amber-600 rounded-lg">
                  <Bell className="w-4 h-4" />
                </div>
                <div>
                  <p className="text-sm font-semibold text-gray-900">Randevu Hatırlatmaları</p>
                  <p className="text-xs text-gray-500">Otomatik randevu öncesi hatırlatma bildirimleri alımı.</p>
                </div>
              </div>
              <input
                type="checkbox"
                checked={remindersEnabled}
                onChange={(e) => setRemindersEnabled(e.target.checked)}
                className="w-4 h-4 text-amber-600 rounded border-gray-300 focus:ring-amber-500 cursor-pointer"
              />
            </label>
          </div>
        )}

        <div className="pt-4 border-t border-gray-100 flex justify-end gap-3">
          <Button type="button" variant="secondary" onClick={onClose}>
            İptal
          </Button>
          <Button type="submit" isLoading={updateMutation.isPending} disabled={isLoading}>
            Tercihleri Kaydet
          </Button>
        </div>
      </form>
    </Modal>
  );
};

import React, { useState, useEffect } from 'react';
import { Bell, AlertCircle, CheckCircle2 } from 'lucide-react';
import { patientsApi } from '../../lib/api/patientsApi';
import { Card } from '../../components/ui/Card';

import { Button } from '../../components/ui/Button';
import { Spinner } from '../../components/ui/Spinner';

export const PatientPreferencesPage: React.FC = () => {
  const [emailEnabled, setEmailEnabled] = useState(true);
  const [smsEnabled, setSmsEnabled] = useState(true);
  const [inAppEnabled, setInAppEnabled] = useState(true);
  const [remindersEnabled, setRemindersEnabled] = useState(true);

  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  useEffect(() => {
    const fetchPreferences = async () => {
      try {
        const data = await patientsApi.getMyPreferences();
        setEmailEnabled(data.email_enabled);

        setSmsEnabled(data.sms_enabled);
        setInAppEnabled(data.in_app_enabled);
        setRemindersEnabled(data.appointment_reminders_enabled);
      } catch (err: any) {
        setError(err.response?.data?.detail || 'İletişim tercihleri yüklenemedi.');
      } finally {
        setLoading(false);
      }
    };
    fetchPreferences();
  }, []);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSuccess(null);
    setSaving(true);

    try {
      await patientsApi.updateMyPreferences({
        email_enabled: emailEnabled,
        sms_enabled: smsEnabled,
        in_app_enabled: inAppEnabled,
        appointment_reminders_enabled: remindersEnabled,
      });
      setSuccess('Bildirim tercihleriniz başarıyla güncellendi.');

    } catch (err: any) {
      setError(err.response?.data?.detail || 'Tercihler güncellenirken bir hata oluştu.');
    } finally {
      setSaving(false);
    }
  };

  if (loading) {
    return (
      <div className="flex justify-center items-center py-16">
        <Spinner size="lg" />
      </div>
    );
  }

  return (
    <div className="max-w-2xl mx-auto space-y-6">
      <div className="flex items-center gap-3">
        <div className="p-3 bg-sky-100 text-sky-700 rounded-xl">
          <Bell className="w-6 h-6" />
        </div>
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Bildirim Tercihleri</h1>
          <p className="text-sm text-gray-600">
            Randevu ve klinik bilgilendirme kanallarınızı yönetin.
          </p>
        </div>
      </div>

      <Card className="p-6">
        {success && (
          <div className="mb-6 p-4 bg-emerald-50 border border-emerald-200 rounded-xl flex items-center gap-3 text-emerald-800 text-sm">
            <CheckCircle2 className="w-5 h-5 text-emerald-600 flex-shrink-0" />
            <span>{success}</span>
          </div>
        )}

        {error && (
          <div className="mb-6 p-4 bg-red-50 border border-red-200 rounded-xl flex items-center gap-3 text-red-800 text-sm">
            <AlertCircle className="w-5 h-5 text-red-600 flex-shrink-0" />
            <span>{error}</span>
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-6">
          <div className="space-y-4 divide-y divide-gray-100">
            <div className="pt-2 flex items-center justify-between">
              <div>
                <h3 className="font-semibold text-gray-900 text-sm">E-Posta Bildirimleri</h3>
                <p className="text-xs text-gray-500">Randevu onay ve detayları e-posta ile gönderilsin.</p>
              </div>
              <input
                type="checkbox"
                checked={emailEnabled}
                onChange={(e) => setEmailEnabled(e.target.checked)}
                className="w-5 h-5 text-sky-600 rounded border-gray-300 focus:ring-sky-500"
              />
            </div>

            <div className="pt-4 flex items-center justify-between">
              <div>
                <h3 className="font-semibold text-gray-900 text-sm">SMS Bildirimleri</h3>
                <p className="text-xs text-gray-500">Önemli hatırlatmalar SMS ile gönderilsin.</p>
              </div>
              <input
                type="checkbox"
                checked={smsEnabled}
                onChange={(e) => setSmsEnabled(e.target.checked)}
                className="w-5 h-5 text-sky-600 rounded border-gray-300 focus:ring-sky-500"
              />
            </div>

            <div className="pt-4 flex items-center justify-between">
              <div>
                <h3 className="font-semibold text-gray-900 text-sm">Uygulama İçi Bildirimler</h3>
                <p className="text-xs text-gray-500">Hasta portalı bildirim kutusunda gösterilsin.</p>
              </div>
              <input
                type="checkbox"
                checked={inAppEnabled}
                onChange={(e) => setInAppEnabled(e.target.checked)}
                className="w-5 h-5 text-sky-600 rounded border-gray-300 focus:ring-sky-500"
              />
            </div>

            <div className="pt-4 flex items-center justify-between">
              <div>
                <h3 className="font-semibold text-gray-900 text-sm">Randevu Hatırlatmaları</h3>
                <p className="text-xs text-gray-500">Yaklaşan randevular öncesinde otomatik hatırlatma al.</p>
              </div>
              <input
                type="checkbox"
                checked={remindersEnabled}
                onChange={(e) => setRemindersEnabled(e.target.checked)}
                className="w-5 h-5 text-sky-600 rounded border-gray-300 focus:ring-sky-500"
              />
            </div>
          </div>

          <div className="pt-4 flex justify-end">
            <Button type="submit" isLoading={saving}>
              Tercihleri Kaydet
            </Button>
          </div>
        </form>
      </Card>
    </div>
  );
};

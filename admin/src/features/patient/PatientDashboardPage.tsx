import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { CalendarPlus, Calendar, Clock, ChevronRight, AlertCircle, Bot, Sparkles } from 'lucide-react';

import { useAuth } from '../../lib/auth/AuthContext';
import { appointmentsApi } from '../../lib/api/appointmentsApi';
import { Appointment, AppointmentStatus } from '../../types';
import { Button } from '../../components/ui/Button';
import { Card } from '../../components/ui/Card';
import { Badge } from '../../components/ui/Badge';
import { Spinner } from '../../components/ui/Spinner';

export const PatientDashboardPage: React.FC = () => {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [appointments, setAppointments] = useState<Appointment[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const fetchAppointments = async () => {
      try {
        const data = await appointmentsApi.getMyAppointments();
        setAppointments(data);
      } catch (err: any) {
        setError(err.response?.data?.detail || 'Randevu bilgileri yüklenemedi.');
      } finally {
        setLoading(false);
      }
    };
    fetchAppointments();
  }, []);

  const upcomingAppointments = appointments.filter(
    (a) =>
      a.status === AppointmentStatus.PENDING || a.status === AppointmentStatus.CONFIRMED
  );

  const nextAppointment = upcomingAppointments.length > 0 ? upcomingAppointments[0] : null;

  if (loading) {
    return (
      <div className="flex justify-center items-center py-16">
        <Spinner size="lg" />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Welcome Banner */}
      <div className="bg-gradient-to-r from-sky-600 to-sky-700 rounded-2xl p-6 sm:p-8 text-white shadow-sm">
        <h1 className="text-2xl sm:text-3xl font-bold tracking-tight">
          Hoş Geldiniz, {user?.patient_profile?.first_name || user?.email}
        </h1>
        <p className="mt-2 text-sky-100 text-sm sm:text-base">
          Dentis Clinic Hasta Portalı üzerinden online randevu alabilir ve mevcut randevularınızı takip edebilirsiniz.
        </p>
      </div>

      {error && (
        <div className="p-4 bg-red-50 border border-red-200 rounded-xl flex items-center gap-3 text-red-800 text-sm">
          <AlertCircle className="w-5 h-5 text-red-600 flex-shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* AI Klinik Triyaj & Bakım Asistanı Hızlı Erişim Kartı */}
      <div className="bg-gradient-to-r from-slate-900 via-sky-950 to-slate-900 rounded-2xl p-6 text-white border border-sky-800/40 flex flex-col sm:flex-row sm:items-center justify-between gap-4 shadow-sm">
        <div className="space-y-1.5">
          <div className="inline-flex items-center gap-1.5 text-xs font-bold text-sky-300 bg-sky-500/20 px-2.5 py-0.5 rounded-full">
            <Sparkles className="w-3.5 h-3.5" />
            <span>YENİ • AI Diş Çürük Ön-Tarama & Klinik Triyaj</span>
          </div>
          <h2 className="text-lg font-bold flex items-center gap-2">
            <Bot className="w-5 h-5 text-sky-400" />
            Muayene Öncesi & Sonrası Akıllı Klinik Asistanım
          </h2>
          <p className="text-xs sm:text-sm text-slate-300 max-w-2xl">
            Şikayetlerinizi ve diş röntgeni/fotoğrafınızı muayene öncesinde taratıp aciliyet skorunuzu öğrenin veya yapılan tedavinize özel iyileşme rehberliği alın.
          </p>
        </div>
        <Button
          onClick={() => navigate('/patient/ai-assistant')}
          className="bg-sky-500 hover:bg-sky-400 text-white font-bold shrink-0 self-start sm:self-center"
        >
          AI Asistanı Aç →
        </Button>
      </div>

      {/* Summary Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* Next Appointment Card */}
        <Card className="p-6">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-lg font-bold text-gray-900 flex items-center gap-2">
              <Clock className="w-5 h-5 text-sky-600" />
              Sıradaki Randevunuz
            </h2>
            {nextAppointment && (
              <Badge
                variant={
                  nextAppointment.status === AppointmentStatus.CONFIRMED
                    ? 'success'
                    : 'warning'
                }
              >
                {nextAppointment.status}
              </Badge>
            )}
          </div>

          {nextAppointment ? (
            <div className="space-y-3 bg-sky-50/50 p-4 rounded-xl border border-sky-100">
              <div className="flex items-center gap-2 text-sm text-gray-700 font-medium">
                <Calendar className="w-4 h-4 text-sky-600" />
                <span>
                  {new Date(nextAppointment.start_datetime).toLocaleDateString('tr-TR', {
                    weekday: 'long',
                    year: 'numeric',
                    month: 'long',
                    day: 'numeric',
                  })}
                </span>
                <span className="font-bold text-sky-900 ml-auto">
                  {new Date(nextAppointment.start_datetime).toLocaleTimeString('tr-TR', {
                    hour: '2-digit',
                    minute: '2-digit',
                  })}
                </span>
              </div>
              {nextAppointment.doctor && (
                <p className="text-sm text-gray-600">
                  <span className="font-medium text-gray-900">Doktor:</span> Dr.{' '}
                  {nextAppointment.doctor.first_name} {nextAppointment.doctor.last_name} (
                  {nextAppointment.doctor.specialty})
                </p>
              )}
              {nextAppointment.service && (
                <p className="text-sm text-gray-600">
                  <span className="font-medium text-gray-900">Hizmet:</span>{' '}
                  {nextAppointment.service.name} ({nextAppointment.service.duration_minutes} dk)
                </p>
              )}
            </div>
          ) : (
            <div className="py-6 text-center text-gray-500 space-y-3">
              <p className="text-sm">Yaklaşan aktif bir randevunuz bulunmamaktadır.</p>
              <Button
                onClick={() => navigate('/patient/book')}
                className="inline-flex items-center gap-2"
              >
                <CalendarPlus className="w-4 h-4" />
                Randevu Al
              </Button>
            </div>
          )}
        </Card>

        {/* Quick Actions & Stats Card */}
        <Card className="p-6 flex flex-col justify-between">
          <div>
            <h2 className="text-lg font-bold text-gray-900 mb-4">Hızlı İşlemler</h2>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <button
                onClick={() => navigate('/patient/book')}
                className="p-4 rounded-xl border border-sky-200 bg-sky-50/50 hover:bg-sky-100/50 text-left transition-colors group"
              >
                <CalendarPlus className="w-6 h-6 text-sky-600 mb-2 group-hover:scale-110 transition-transform" />
                <h3 className="font-bold text-sky-900 text-sm">Yeni Randevu Al</h3>
                <p className="text-xs text-sky-700 mt-1">Uygun tarih ve saati seçin</p>
              </button>

              <button
                onClick={() => navigate('/patient/appointments')}
                className="p-4 rounded-xl border border-gray-200 bg-gray-50/50 hover:bg-gray-100/50 text-left transition-colors group"
              >
                <Calendar className="w-6 h-6 text-gray-600 mb-2 group-hover:scale-110 transition-transform" />
                <h3 className="font-bold text-gray-900 text-sm">Randevularım</h3>
                <p className="text-xs text-gray-600 mt-1">
                  {upcomingAppointments.length} aktif randevunuz var
                </p>
              </button>
            </div>
          </div>

          <div className="mt-6 pt-4 border-t border-gray-100 flex items-center justify-between">
            <button
              onClick={() => navigate('/patient/profile')}
              className="text-sm font-medium text-sky-600 hover:text-sky-700 inline-flex items-center gap-1"
            >
              Profil Bilgilerimi Düzenle <ChevronRight className="w-4 h-4" />
            </button>
          </div>
        </Card>
      </div>
    </div>
  );
};

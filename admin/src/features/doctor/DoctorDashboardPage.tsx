import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Calendar, CheckCircle2, XCircle, Clock, AlertTriangle, Coffee, ArrowRight } from 'lucide-react';
import { Card } from '../../components/ui/Card';
import { Badge } from '../../components/ui/Badge';
import { Button } from '../../components/ui/Button';
import { Spinner } from '../../components/ui/Spinner';
import { DoctorDashboard } from '../../types';
import { getDoctorDashboard } from '../../lib/api/doctorPortalApi';

import { DoctorQuickAppointmentModal } from './DoctorQuickAppointmentModal';
import { DoctorGlobalTriageQueueCard } from '../clinical-ai/DoctorGlobalTriageQueueCard';
import { Plus } from 'lucide-react';

export const DoctorDashboardPage: React.FC = () => {
  const navigate = useNavigate();
  const [data, setData] = useState<DoctorDashboard | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [isQuickAppointmentOpen, setIsQuickAppointmentOpen] = useState(false);

  const fetchDashboard = async () => {
    setIsLoading(true);
    setError(null);
    try {
      const res = await getDoctorDashboard();
      setData(res);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Gösterge paneli yüklenirken hata oluştu.');
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchDashboard();
  }, []);

  if (isLoading) {
    return (
      <div className="flex items-center justify-center min-h-[400px]">
        <Spinner size="lg" />
      </div>
    );
  }

  if (error || !data) {
    return (
      <div className="p-6 bg-red-50 border border-red-200 rounded-xl text-red-700">
        <p className="font-semibold">{error || 'Veriler yüklenemedi.'}</p>
        <Button size="sm" variant="outline" onClick={fetchDashboard} className="mt-3">
          Tekrar Dene
        </Button>
      </div>
    );
  }

  const formatDateTime = (iso: string) => {
    const dt = new Date(iso);
    return dt.toLocaleString('tr-TR', {
      day: '2-digit',
      month: '2-digit',
      year: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    });
  };

  return (
    <div className="space-y-6">
      {/* Header Banner */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 bg-emerald-700 text-white p-6 rounded-2xl shadow-sm">
        <div>
          <h1 className="text-2xl font-bold">Hoş Geldiniz, Doktor Paneliniz</h1>
          <p className="text-emerald-100 text-sm mt-1">
            Bugünkü ajandanızı ve klinik işlemlerinizi güvenle yönetin.
          </p>
        </div>
        <div className="flex gap-2 flex-wrap">
          <Button
            onClick={() => setIsQuickAppointmentOpen(true)}
            className="bg-emerald-500 hover:bg-emerald-600 text-white border-none font-semibold text-sm shadow-xs"
          >
            <Plus className="w-4 h-4 mr-1.5" />
            Hızlı Randevu
          </Button>
          <Button
            variant="primary"
            onClick={() => navigate('/doctor/schedule')}
            className="font-semibold text-sm shadow-xs"
          >
            <Clock className="w-4 h-4 mr-2" />
            Çalışma Takvimim
          </Button>
        </div>
      </div>

      <DoctorQuickAppointmentModal
        isOpen={isQuickAppointmentOpen}
        onClose={() => {
          setIsQuickAppointmentOpen(false);
          fetchDashboard();
        }}
      />

      <DoctorGlobalTriageQueueCard />

      {/* Metrics Grid */}
      <div className="grid grid-cols-2 md:grid-cols-5 gap-4">
        <Card className="p-4 bg-white border-l-4 border-l-sky-500 shadow-sm">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-xs font-semibold uppercase text-gray-500">Bugünkü Randevu</p>
              <h3 className="text-2xl font-extrabold text-gray-900 mt-1">{data.today_appointment_count}</h3>
            </div>
            <div className="p-2.5 bg-sky-50 text-sky-600 rounded-xl">
              <Calendar className="w-5 h-5" />
            </div>
          </div>
        </Card>

        <Card className="p-4 bg-white border-l-4 border-l-indigo-500 shadow-sm">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-xs font-semibold uppercase text-gray-500">Gelecek Randevu</p>
              <h3 className="text-2xl font-extrabold text-gray-900 mt-1">{data.upcoming_appointment_count}</h3>
            </div>
            <div className="p-2.5 bg-indigo-50 text-indigo-600 rounded-xl">
              <Clock className="w-5 h-5" />
            </div>
          </div>
        </Card>

        <Card className="p-4 bg-white border-l-4 border-l-emerald-500 shadow-sm">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-xs font-semibold uppercase text-gray-500">Tamamlanan (Bugün)</p>
              <h3 className="text-2xl font-extrabold text-gray-900 mt-1">{data.completed_today_count}</h3>
            </div>
            <div className="p-2.5 bg-emerald-50 text-emerald-600 rounded-xl">
              <CheckCircle2 className="w-5 h-5" />
            </div>
          </div>
        </Card>

        <Card className="p-4 bg-white border-l-4 border-l-rose-500 shadow-sm">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-xs font-semibold uppercase text-gray-500">İptal Edilen</p>
              <h3 className="text-2xl font-extrabold text-gray-900 mt-1">{data.cancelled_today_count}</h3>
            </div>
            <div className="p-2.5 bg-rose-50 text-rose-600 rounded-xl">
              <XCircle className="w-5 h-5" />
            </div>
          </div>
        </Card>

        <Card className="p-4 bg-white border-l-4 border-l-amber-500 shadow-sm col-span-2 md:col-span-1">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-xs font-semibold uppercase text-gray-500">No-Show (Gelmedi)</p>
              <h3 className="text-2xl font-extrabold text-gray-900 mt-1">{data.no_show_count}</h3>
            </div>
            <div className="p-2.5 bg-amber-50 text-amber-600 rounded-xl">
              <AlertTriangle className="w-5 h-5" />
            </div>
          </div>
        </Card>
      </div>

      {/* Main Row */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Next Appointment Card */}
        <div className="lg:col-span-2 space-y-6">
          <Card className="p-6">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-lg font-bold text-gray-900 flex items-center gap-2">
                <Clock className="w-5 h-5 text-emerald-600" />
                Sıradaki Randevunuz
              </h2>
              <Button
                variant="outline"
                size="sm"
                onClick={() => navigate('/doctor/appointments')}
              >
                Tümünü Gör <ArrowRight className="w-4 h-4 ml-1" />
              </Button>
            </div>

            {data.next_appointment ? (
              <div className="p-5 bg-emerald-50/50 border border-emerald-100 rounded-xl flex flex-col sm:flex-row sm:items-center justify-between gap-4">
                <div className="space-y-1">
                  <div className="flex items-center gap-2">
                    <Badge variant="info">{data.next_appointment.status}</Badge>
                    <span className="text-sm font-semibold text-emerald-900">
                      {formatDateTime(data.next_appointment.start_datetime)}
                    </span>
                  </div>
                  <h3 className="text-base font-bold text-gray-900 mt-1">
                    {data.next_appointment.patient?.first_name} {data.next_appointment.patient?.last_name}
                  </h3>
                  <p className="text-sm text-gray-600">
                    Hizmet: {data.next_appointment.service?.name}
                  </p>
                  <p className="text-xs text-gray-500">
                    İletişim: {data.next_appointment.patient?.phone}
                  </p>
                </div>
                <Button
                  onClick={() => navigate(`/doctor/appointments/${data.next_appointment?.id}`)}
                  className="bg-emerald-600 hover:bg-emerald-700 text-white self-start sm:self-center"
                >
                  Detaya Git
                </Button>
              </div>
            ) : (
              <div className="p-8 text-center bg-gray-50 rounded-xl text-gray-500">
                Yaklaşan randevunuz bulunmamaktadır.
              </div>
            )}
          </Card>
        </div>

        {/* Pending Time Off Widget */}
        <div className="space-y-6">
          <Card className="p-6">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-lg font-bold text-gray-900 flex items-center gap-2">
                <Coffee className="w-5 h-5 text-amber-600" />
                İzin Taleplerim
              </h2>
              <Button
                variant="outline"
                size="sm"
                onClick={() => navigate('/doctor/time-off')}
              >
                Yönet <ArrowRight className="w-4 h-4 ml-1" />
              </Button>
            </div>

            {data.pending_time_off_requests.length > 0 ? (
              <div className="space-y-3">
                {data.pending_time_off_requests.map((to) => (
                  <div key={to.id} className="p-3 bg-amber-50 border border-amber-200 rounded-lg text-xs space-y-1">
                    <div className="flex justify-between items-center">
                      <span className="font-semibold text-amber-900">Beklemede (PENDING)</span>
                      <span className="text-amber-700">{new Date(to.start_datetime).toLocaleDateString('tr-TR')}</span>
                    </div>
                    {to.reason && <p className="text-gray-700">Nedeni: {to.reason}</p>}
                    {to.affected_appointments_count > 0 && (
                      <p className="text-amber-800 font-medium">
                        ⚠️ {to.affected_appointments_count} randevu etkileniyor
                      </p>
                    )}
                  </div>
                ))}
              </div>
            ) : (
              <div className="p-6 text-center bg-gray-50 rounded-xl text-xs text-gray-500">
                Bekleyen izin talebiniz yok.
              </div>
            )}
          </Card>
        </div>
      </div>
    </div>
  );
};

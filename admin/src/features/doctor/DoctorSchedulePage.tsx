import React, { useEffect, useState } from 'react';
import { Clock, Calendar, Coffee, AlertCircle, RotateCw } from 'lucide-react';
import { Card } from '../../components/ui/Card';
import { Badge } from '../../components/ui/Badge';
import { Button } from '../../components/ui/Button';
import { Spinner } from '../../components/ui/Spinner';
import { getDoctorSchedule } from '../../lib/api/doctorPortalApi';

export const DoctorSchedulePage: React.FC = () => {
  const [scheduleData, setScheduleData] = useState<{
    working_periods: any[];
    appointments: any[];
    approved_time_off?: any[];
    approved_time_offs?: any[];
  } | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  const fetchSchedule = async () => {
    setIsLoading(true);
    setError(null);
    try {
      const data = await getDoctorSchedule();
      setScheduleData(data);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Çalışma takvimi yüklenemedi.');
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchSchedule();
  }, []);

  const getDayName = (dayIndex: number) => {
    const days = ['Pazartesi', 'Salı', 'Çarşamba', 'Perşembe', 'Cuma', 'Cumartesi', 'Pazar'];
    return days[dayIndex] || `Gün ${dayIndex}`;
  };

  const formatDateTime = (iso: string) => {
    return new Date(iso).toLocaleString('tr-TR', {
      day: '2-digit',
      month: '2-digit',
      year: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    });
  };

  if (isLoading) {
    return (
      <div className="flex justify-center py-12">
        <Spinner size="lg" />
      </div>
    );
  }

  if (error || !scheduleData) {
    return (
      <div className="p-6 bg-red-50 border border-red-200 rounded-xl space-y-4 max-w-lg">
        <div className="flex items-center gap-3 text-red-800">
          <AlertCircle className="w-5 h-5 text-red-600 flex-shrink-0" />
          <div>
            <h3 className="font-bold text-sm">Çalışma takvimi yüklenemedi</h3>
            <p className="text-xs text-red-600 mt-0.5">{error || 'Sunucu hatası oluştu.'}</p>
          </div>
        </div>
        <Button
          onClick={fetchSchedule}
          className="bg-red-600 hover:bg-red-700 text-white text-xs font-semibold"
        >
          <RotateCw className="w-3.5 h-3.5 mr-1.5" />
          Tekrar Dene
        </Button>
      </div>
    );
  }

  const approvedTimeOffs = scheduleData.approved_time_off || scheduleData.approved_time_offs || [];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Çalışma Takvimim & Programım</h1>
        <p className="text-sm text-gray-500">
          Haftalık çalışma saatleriniz, planlı randevularınız ve onaylanmış izin dönemleriniz.
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* Working Hours */}
        <Card className="p-6 space-y-4">
          <h2 className="text-lg font-bold text-gray-900 flex items-center gap-2 border-b pb-3">
            <Clock className="w-5 h-5 text-emerald-600" />
            Haftalık Çalışma Saatleri
          </h2>

          {scheduleData.working_periods.length === 0 ? (
            <p className="text-sm text-gray-500 italic">Tanımlı çalışma saati bulunmuyor.</p>
          ) : (
            <div className="space-y-2">
              {scheduleData.working_periods.map((wp: any) => (
                <div
                  key={wp.id}
                  className="flex items-center justify-between p-3 bg-gray-50 border rounded-lg text-sm"
                >
                  <span className="font-semibold text-gray-800">{getDayName(wp.day_of_week)}</span>
                  <Badge variant="info">
                    {wp.start_time.substring(0, 5)} - {wp.end_time.substring(0, 5)}
                  </Badge>
                </div>
              ))}
            </div>
          )}
        </Card>

        {/* Approved Time Off Periods */}
        <Card className="p-6 space-y-4">
          <h2 className="text-lg font-bold text-gray-900 flex items-center gap-2 border-b pb-3">
            <Coffee className="w-5 h-5 text-amber-600" />
            Onaylanmış İzin Dönemleri
          </h2>

          {approvedTimeOffs.length === 0 ? (
            <p className="text-sm text-gray-500 italic">Onaylanmış aktif izin bulunmuyor.</p>
          ) : (
            <div className="space-y-2">
              {approvedTimeOffs.map((to: any) => (
                <div
                  key={to.id}
                  className="p-3 bg-amber-50 border border-amber-200 rounded-lg text-xs space-y-1"
                >
                  <div className="flex justify-between font-semibold text-amber-900">
                    <span>Onaylı İzin</span>
                    <Badge variant="success">APPROVED</Badge>
                  </div>
                  <p className="text-gray-700">
                    {formatDateTime(to.start_datetime)} &mdash; {formatDateTime(to.end_datetime)}
                  </p>
                  {to.reason && <p className="text-gray-500">Sebep: {to.reason}</p>}
                </div>
              ))}
            </div>
          )}
        </Card>
      </div>

      {/* Upcoming Appointments List */}
      <Card className="p-6 space-y-4">
        <h2 className="text-lg font-bold text-gray-900 flex items-center gap-2 border-b pb-3">
          <Calendar className="w-5 h-5 text-sky-600" />
          Takvimdeki Randevular ({scheduleData.appointments.length})
        </h2>

        {scheduleData.appointments.length === 0 ? (
          <p className="text-sm text-gray-500 italic">Takviminizde kayıtlı randevu bulunmuyor.</p>
        ) : (
          <div className="space-y-2">
            {scheduleData.appointments.map((app: any) => (
              <div
                key={app.id}
                className="flex items-center justify-between p-3.5 bg-white border rounded-xl hover:shadow-sm transition-shadow"
              >
                <div className="space-y-0.5">
                  <div className="flex items-center gap-2">
                    <span className="text-xs font-semibold text-emerald-700">
                      {formatDateTime(app.start_datetime)}
                    </span>
                    <Badge variant="info">{app.status}</Badge>
                  </div>
                  <p className="text-sm font-bold text-gray-900">
                    {app.patient?.first_name} {app.patient?.last_name} &mdash; {app.service?.name}
                  </p>
                </div>
              </div>
            ))}
          </div>
        )}
      </Card>
    </div>
  );
};

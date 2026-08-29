import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Clock, Eye } from 'lucide-react';
import { Card } from '../../components/ui/Card';
import { Badge } from '../../components/ui/Badge';
import { Button } from '../../components/ui/Button';
import { Input } from '../../components/ui/Input';
import { Select } from '../../components/ui/Select';
import { Spinner } from '../../components/ui/Spinner';
import { Appointment, AppointmentStatus } from '../../types';
import { getDoctorAppointments } from '../../lib/api/doctorPortalApi';

import { DoctorQuickAppointmentModal } from './DoctorQuickAppointmentModal';
import { Plus } from 'lucide-react';

export const DoctorAppointmentsPage: React.FC = () => {
  const navigate = useNavigate();
  const [appointments, setAppointments] = useState<Appointment[]>([]);
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [isQuickAppointmentOpen, setIsQuickAppointmentOpen] = useState<boolean>(false);

  const [dateFilter, setDateFilter] = useState<string>('');
  const [statusFilter, setStatusFilter] = useState<string>('');

  const fetchAppointments = async () => {
    setIsLoading(true);
    setError(null);
    try {
      const data = await getDoctorAppointments({
        date: dateFilter || undefined,
        status: statusFilter || undefined,
      });
      setAppointments(data);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Randevular yüklenirken hata oluştu.');
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchAppointments();
  }, [dateFilter, statusFilter]);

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

  const getStatusBadge = (status: AppointmentStatus) => {
    switch (status) {
      case AppointmentStatus.CONFIRMED:
        return <Badge variant="info">Onaylı</Badge>;
      case AppointmentStatus.COMPLETED:
        return <Badge variant="success">Tamamlandı</Badge>;
      case AppointmentStatus.CANCELLED:
        return <Badge variant="danger">İptal Edildi</Badge>;
      case AppointmentStatus.NO_SHOW:
        return <Badge variant="warning">Gelmedi</Badge>;
      default:
        return <Badge variant="default">{status}</Badge>;
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Randevularım</h1>
          <p className="text-sm text-gray-500">Size atanmış tüm randevuları filtreleyin ve inceleyin.</p>
        </div>
        <Button
          onClick={() => setIsQuickAppointmentOpen(true)}
          className="bg-emerald-600 hover:bg-emerald-700 text-white font-semibold text-sm shadow-xs"
        >
          <Plus className="w-4 h-4 mr-1.5" />
          Yeni Randevu
        </Button>
      </div>

      <DoctorQuickAppointmentModal
        isOpen={isQuickAppointmentOpen}
        onClose={() => {
          setIsQuickAppointmentOpen(false);
          fetchAppointments();
        }}
      />

      {/* Filter Bar */}
      <Card className="p-4 bg-white shadow-sm">
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 items-end">
          <div>
            <Input
              label="Tarih Filtresi"
              type="date"
              value={dateFilter}
              onChange={(e) => setDateFilter(e.target.value)}
            />
          </div>

          <div>
            <Select
              label="Durum Filtresi"
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              options={[
                { value: '', label: 'Tüm Durumlar' },
                { value: 'CONFIRMED', label: 'Onaylı (CONFIRMED)' },
                { value: 'COMPLETED', label: 'Tamamlandı (COMPLETED)' },
                { value: 'NO_SHOW', label: 'Gelmedi (NO_SHOW)' },
                { value: 'CANCELLED', label: 'İptal Edildi (CANCELLED)' },
              ]}
            />
          </div>

          <div>
            <Button
              variant="outline"
              onClick={() => {
                setDateFilter('');
                setStatusFilter('');
              }}
              className="w-full"
            >
              Filtreleri Temizle
            </Button>
          </div>
        </div>
      </Card>

      {/* Appointment List */}
      {isLoading ? (
        <div className="flex justify-center py-12">
          <Spinner size="lg" />
        </div>
      ) : error ? (
        <div className="p-4 bg-red-50 text-red-700 rounded-xl">{error}</div>
      ) : appointments.length === 0 ? (
        <Card className="p-12 text-center text-gray-500">
          Belirtilen kriterlere uygun randevu bulunamadı.
        </Card>
      ) : (
        <div className="space-y-3">
          {appointments.map((app) => (
            <Card
              key={app.id}
              className="p-5 hover:shadow-md transition-shadow flex flex-col md:flex-row md:items-center justify-between gap-4 border border-gray-200"
            >
              <div className="space-y-1">
                <div className="flex items-center gap-3">
                  {getStatusBadge(app.status)}
                  <span className="text-sm font-semibold text-gray-900 flex items-center gap-1">
                    <Clock className="w-4 h-4 text-emerald-600 inline" />
                    {formatDateTime(app.start_datetime)}
                  </span>
                </div>
                <h3 className="text-base font-bold text-gray-900 mt-1">
                  Hasta: {app.patient?.first_name} {app.patient?.last_name}
                </h3>
                <p className="text-sm text-gray-600">Hizmet: {app.service?.name}</p>
                {app.notes && (
                  <p className="text-xs text-gray-500 italic truncate max-w-xl">Not: {app.notes}</p>
                )}
              </div>

              <div className="flex items-center gap-2 self-start md:self-center">
                <Button
                  onClick={() => navigate(`/doctor/appointments/${app.id}`)}
                  className="bg-emerald-600 hover:bg-emerald-700 text-white"
                  size="sm"
                >
                  <Eye className="w-4 h-4 mr-1.5" />
                  Randevu & İşlemler
                </Button>
              </div>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
};

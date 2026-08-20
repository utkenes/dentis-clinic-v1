import React, { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { Clock, Filter, Eye, User, Stethoscope, Briefcase, Check, X, CheckCircle, UserX } from 'lucide-react';
import { appointmentsApi } from '../../lib/api/appointmentsApi';
import { doctorsApi } from '../../lib/api/doctorsApi';
import { Table, Column } from '../../components/ui/Table';
import { Badge } from '../../components/ui/Badge';
import { Button } from '../../components/ui/Button';
import { Input } from '../../components/ui/Input';
import { Select } from '../../components/ui/Select';
import { Modal } from '../../components/ui/Modal';
import { Appointment, AppointmentStatus } from '../../types';
import { formatDate, formatTime, formatDateTime } from '../../lib/utils/formatters';

export const AppointmentsPage: React.FC = () => {
  const queryClient = useQueryClient();
  const [selectedDate, setSelectedDate] = useState<string>('');
  const [selectedDoctorId, setSelectedDoctorId] = useState<string>('');
  const [selectedStatus, setSelectedStatus] = useState<string>('');
  const [viewAppointment, setViewAppointment] = useState<Appointment | null>(null);
  const [statusError, setStatusError] = useState<string | null>(null);

  const { data: doctors = [] } = useQuery({
    queryKey: ['doctors'],
    queryFn: () => doctorsApi.getDoctors(),
  });

  const { data: appointments = [], isLoading, isError, error } = useQuery({
    queryKey: ['appointments', selectedDate, selectedDoctorId, selectedStatus],
    queryFn: () =>
      appointmentsApi.getAppointments({
        date: selectedDate || undefined,
        doctor_id: selectedDoctorId ? parseInt(selectedDoctorId, 10) : undefined,
        status: (selectedStatus as AppointmentStatus) || undefined,
      }),
  });

  const statusMutation = useMutation({
    mutationFn: ({ id, status }: { id: number; status: AppointmentStatus }) =>
      appointmentsApi.updateStatus(id, status),
    onSuccess: (updatedApp) => {
      queryClient.invalidateQueries({ queryKey: ['appointments'] });
      queryClient.invalidateQueries({ queryKey: ['dashboard-summary'] });
      setStatusError(null);
      if (viewAppointment && viewAppointment.id === updatedApp.id) {
        setViewAppointment(updatedApp);
      }
    },
    onError: (err: any) => {
      setStatusError(err.response?.data?.detail || 'Randevu durumu güncellenemedi.');
    },
  });

  const getStatusBadge = (status: AppointmentStatus) => {
    switch (status) {
      case AppointmentStatus.CONFIRMED:
        return <Badge variant="success">Onaylandı</Badge>;
      case AppointmentStatus.PENDING:
        return <Badge variant="warning">Beklemede</Badge>;
      case AppointmentStatus.COMPLETED:
        return <Badge variant="info">Tamamlandı</Badge>;
      case AppointmentStatus.CANCELLED:
        return <Badge variant="danger">İptal Edildi</Badge>;
      case AppointmentStatus.NO_SHOW:
        return <Badge variant="default" className="bg-purple-100 text-purple-800 border-purple-200">Gelinmedi</Badge>;
      default:
        return <Badge variant="default">{status}</Badge>;
    }
  };

  const columns: Column<Appointment>[] = [
    {
      key: 'patient',
      header: 'Hasta',
      render: (item) => (
        <div>
          <p className="font-semibold text-gray-900">
            {item.patient ? `${item.patient.first_name} ${item.patient.last_name}` : `Hasta #${item.patient_id}`}
          </p>
          {item.patient?.phone && <p className="text-xs text-gray-500">{item.patient.phone}</p>}
        </div>
      ),
    },
    {
      key: 'doctor',
      header: 'Doktor',
      render: (item) => (
        <span className="font-medium">
          {item.doctor ? `Dr. ${item.doctor.first_name} ${item.doctor.last_name}` : `Doktor #${item.doctor_id}`}
        </span>
      ),
    },
    {
      key: 'service',
      header: 'Hizmet',
      render: (item) => <span>{item.service ? item.service.name : `Hizmet #${item.service_id}`}</span>,
    },
    {
      key: 'date',
      header: 'Tarih',
      render: (item) => <span>{formatDate(item.start_datetime)}</span>,
    },
    {
      key: 'time',
      header: 'Saat Dilimi',
      render: (item) => (
        <div className="flex items-center gap-1 text-xs font-medium text-gray-700">
          <Clock className="w-3.5 h-3.5 text-sky-600" />
          <span>{`${formatTime(item.start_datetime)} - ${formatTime(item.end_datetime)}`}</span>
        </div>
      ),
    },
    {
      key: 'status',
      header: 'Durum',
      render: (item) => getStatusBadge(item.status),
    },
    {
      key: 'actions',
      header: 'İşlemler',
      render: (item) => (
        <div className="flex items-center gap-1.5">
          {item.status === AppointmentStatus.PENDING && (
            <>
              <Button
                variant="primary"
                size="sm"
                onClick={() => statusMutation.mutate({ id: item.id, status: AppointmentStatus.CONFIRMED })}
                isLoading={statusMutation.isPending}
                title="Onayla"
              >
                <Check className="w-3.5 h-3.5 mr-1" /> Onayla
              </Button>
              <Button
                variant="danger"
                size="sm"
                onClick={() => statusMutation.mutate({ id: item.id, status: AppointmentStatus.CANCELLED })}
                isLoading={statusMutation.isPending}
                title="İptal Et"
              >
                <X className="w-3.5 h-3.5 mr-1" /> İptal
              </Button>
            </>
          )}

          {item.status === AppointmentStatus.CONFIRMED && (
            <>
              <Button
                variant="primary"
                size="sm"
                onClick={() => statusMutation.mutate({ id: item.id, status: AppointmentStatus.COMPLETED })}
                isLoading={statusMutation.isPending}
                title="Tamamlandı İşaretle"
              >
                <CheckCircle className="w-3.5 h-3.5 mr-1" /> Tamamla
              </Button>
              <Button
                variant="outline"
                size="sm"
                onClick={() => statusMutation.mutate({ id: item.id, status: AppointmentStatus.NO_SHOW })}
                isLoading={statusMutation.isPending}
                title="Gelinmedi İşaretle"
              >
                <UserX className="w-3.5 h-3.5 mr-1 text-purple-600" /> Gelinmedi
              </Button>
              <Button
                variant="danger"
                size="sm"
                onClick={() => statusMutation.mutate({ id: item.id, status: AppointmentStatus.CANCELLED })}
                isLoading={statusMutation.isPending}
                title="İptal Et"
              >
                <X className="w-3.5 h-3.5" />
              </Button>
            </>
          )}

          <Button variant="ghost" size="sm" onClick={() => setViewAppointment(item)}>
            <Eye className="w-4 h-4 text-sky-600" /> Detay
          </Button>
        </div>
      ),
    },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Randevu Yönetimi</h1>
          <p className="text-gray-500 text-sm mt-1">Kliniğin tüm aktif, tamamlanan ve iptal randevu kayıtları.</p>
        </div>
      </div>

      {statusError && (
        <div className="p-4 bg-rose-50 border border-rose-200 rounded-xl text-rose-800 text-sm font-medium flex items-center justify-between">
          <span>{statusError}</span>
          <button onClick={() => setStatusError(null)} className="text-rose-500 hover:text-rose-700 font-bold ml-2">×</button>
        </div>
      )}

      {/* Filters Bar */}
      <div className="bg-white p-4 rounded-xl border border-gray-200 shadow-sm flex flex-col md:flex-row gap-4 items-center justify-between">
        <div className="flex items-center gap-2 text-sm font-semibold text-gray-700 w-full md:w-auto">
          <Filter className="w-4 h-4 text-sky-600" />
          <span>Filtrele:</span>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 w-full md:w-auto flex-1 max-w-3xl">
          <Input
            type="date"
            value={selectedDate}
            onChange={(e) => setSelectedDate(e.target.value)}
            placeholder="Tarih Seç"
          />

          <Select
            value={selectedDoctorId}
            onChange={(e) => setSelectedDoctorId(e.target.value)}
            placeholder="Tüm Doktorlar"
            options={doctors.map((d) => ({
              value: d.id,
              label: `Dr. ${d.first_name} ${d.last_name}`,
            }))}
          />

          <Select
            value={selectedStatus}
            onChange={(e) => setSelectedStatus(e.target.value)}
            placeholder="Tüm Durumlar"
            options={[
              { value: AppointmentStatus.PENDING, label: 'Beklemede' },
              { value: AppointmentStatus.CONFIRMED, label: 'Onaylandı' },
              { value: AppointmentStatus.COMPLETED, label: 'Tamamlandı' },
              { value: AppointmentStatus.CANCELLED, label: 'İptal Edildi' },
            ]}
          />
        </div>

        {(selectedDate || selectedDoctorId || selectedStatus) && (
          <Button
            variant="ghost"
            size="sm"
            onClick={() => {
              setSelectedDate('');
              setSelectedDoctorId('');
              setSelectedStatus('');
            }}
          >
            Filtreleri Temizle
          </Button>
        )}
      </div>

      {/* Table */}
      <Table
        columns={columns}
        data={appointments}
        isLoading={isLoading}
        error={isError ? (error as any)?.message || 'Randevular yüklenemedi.' : null}
        keyExtractor={(item) => item.id}
        emptyMessage="Kriterlere uygun randevu kaydı bulunamadı."
      />

      {/* Appointment Detail Modal */}
      <Modal
        isOpen={!!viewAppointment}
        onClose={() => setViewAppointment(null)}
        title="Randevu Detay Bilgisi"
        maxWidth="lg"
      >
        {viewAppointment && (
          <div className="space-y-6">
            <div className="flex items-center justify-between pb-4 border-b border-gray-100">
              <span className="text-xs font-semibold text-gray-400 uppercase tracking-wider">
                Randevu No: #{viewAppointment.id}
              </span>
              <div>{getStatusBadge(viewAppointment.status)}</div>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div className="p-3 bg-gray-50 rounded-xl space-y-1">
                <div className="flex items-center gap-1.5 text-xs text-gray-500 font-medium">
                  <User className="w-4 h-4 text-sky-600" /> Hasta
                </div>
                <p className="font-bold text-gray-900">
                  {viewAppointment.patient
                    ? `${viewAppointment.patient.first_name} ${viewAppointment.patient.last_name}`
                    : `Hasta #${viewAppointment.patient_id}`}
                </p>
                {viewAppointment.patient?.phone && (
                  <p className="text-xs text-gray-600">{viewAppointment.patient.phone}</p>
                )}
                {viewAppointment.patient?.email && (
                  <p className="text-xs text-gray-500">{viewAppointment.patient.email}</p>
                )}
              </div>

              <div className="p-3 bg-gray-50 rounded-xl space-y-1">
                <div className="flex items-center gap-1.5 text-xs text-gray-500 font-medium">
                  <Stethoscope className="w-4 h-4 text-indigo-600" /> Doktor
                </div>
                <p className="font-bold text-gray-900">
                  {viewAppointment.doctor
                    ? `Dr. ${viewAppointment.doctor.first_name} ${viewAppointment.doctor.last_name}`
                    : `Doktor #${viewAppointment.doctor_id}`}
                </p>
                {viewAppointment.doctor?.specialty && (
                  <p className="text-xs text-gray-600">{viewAppointment.doctor.specialty}</p>
                )}
              </div>
            </div>

            <div className="p-3 bg-gray-50 rounded-xl space-y-1">
              <div className="flex items-center gap-1.5 text-xs text-gray-500 font-medium">
                <Briefcase className="w-4 h-4 text-amber-600" /> Hizmet & Süre
              </div>
              <p className="font-bold text-gray-900">
                {viewAppointment.service ? viewAppointment.service.name : `Hizmet #${viewAppointment.service_id}`}
              </p>
              {viewAppointment.service?.duration_minutes && (
                <p className="text-xs text-gray-600">{viewAppointment.service.duration_minutes} Dakika</p>
              )}
            </div>

            <div className="grid grid-cols-2 gap-4 text-sm">
              <div>
                <p className="text-xs font-medium text-gray-500">Başlangıç Zamanı</p>
                <p className="font-semibold text-gray-900 mt-0.5">{formatDateTime(viewAppointment.start_datetime)}</p>
              </div>
              <div>
                <p className="text-xs font-medium text-gray-500">Bitiş Zamanı</p>
                <p className="font-semibold text-gray-900 mt-0.5">{formatDateTime(viewAppointment.end_datetime)}</p>
              </div>
            </div>

            {viewAppointment.notes && (
              <div className="p-3 bg-amber-50/50 border border-amber-100 rounded-xl">
                <p className="text-xs font-semibold text-amber-800">Hasta Notları</p>
                <p className="text-sm text-gray-800 mt-1">{viewAppointment.notes}</p>
              </div>
            )}

            <div className="pt-4 border-t border-gray-100 flex justify-end">
              <Button variant="secondary" onClick={() => setViewAppointment(null)}>
                Kapat
              </Button>
            </div>
          </div>
        )}
      </Modal>
    </div>
  );
};

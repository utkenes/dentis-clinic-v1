import React from 'react';
import { useQuery } from '@tanstack/react-query';
import { useNavigate } from 'react-router-dom';
import { Calendar, Stethoscope, Briefcase, Users, ArrowRight, Clock, CheckCircle } from 'lucide-react';
import { appointmentsApi } from '../../lib/api/appointmentsApi';
import { doctorsApi } from '../../lib/api/doctorsApi';
import { servicesApi } from '../../lib/api/servicesApi';
import { Card } from '../../components/ui/Card';
import { Button } from '../../components/ui/Button';
import { Table, Column } from '../../components/ui/Table';
import { Badge } from '../../components/ui/Badge';
import { Appointment, AppointmentStatus } from '../../types';
import { formatTime } from '../../lib/utils/formatters';

export const DashboardPage: React.FC = () => {
  const navigate = useNavigate();

  const { data: appointments = [], isLoading: isLoadingAppointments } = useQuery({
    queryKey: ['appointments'],
    queryFn: () => appointmentsApi.getAppointments(),
  });

  const { data: doctors = [] } = useQuery({
    queryKey: ['doctors'],
    queryFn: () => doctorsApi.getDoctors(),
  });

  const { data: services = [] } = useQuery({
    queryKey: ['services'],
    queryFn: () => servicesApi.getServices(),
  });

  const todayStr = new Date().toISOString().split('T')[0];

  const todayAppointments = appointments.filter(
    (app) => app.start_datetime.split('T')[0] === todayStr
  );

  const upcomingAppointments = appointments.filter(
    (app) => app.status === AppointmentStatus.CONFIRMED || app.status === AppointmentStatus.PENDING
  );

  const activeDoctors = doctors.filter((doc) => doc.is_active);
  const activeServices = services.filter((srv) => srv.is_active);

  const getStatusBadge = (status: AppointmentStatus) => {
    switch (status) {
      case AppointmentStatus.CONFIRMED:
        return <Badge variant="success">Onaylandı</Badge>;
      case AppointmentStatus.PENDING:
        return <Badge variant="warning">Beklemede</Badge>;
      case AppointmentStatus.COMPLETED:
        return <Badge variant="info" className="font-semibold">Tamamlandı</Badge>;
      case AppointmentStatus.CANCELLED:
        return <Badge variant="danger">İptal Edildi</Badge>;
      default:
        return <Badge variant="default">{status}</Badge>;
    }
  };

  const appointmentColumns: Column<Appointment>[] = [
    {
      key: 'patient',
      header: 'Hasta',
      render: (item) => (
        <span className="font-semibold text-gray-900">
          {item.patient ? `${item.patient.first_name} ${item.patient.last_name}` : `Hasta #${item.patient_id}`}
        </span>
      ),
    },
    {
      key: 'doctor',
      header: 'Doktor',
      render: (item) => (
        <span>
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
      key: 'time',
      header: 'Saat',
      render: (item) => (
        <div className="flex items-center gap-1.5 text-xs text-gray-600 font-medium">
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
  ];

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Klinik Genel Bakış</h1>
        <p className="text-gray-500 text-sm mt-1">Bugünün randevu durumu ve aktif klinik istatistikleri.</p>
      </div>

      {/* Metrics Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6">
        <Card className="hover:border-sky-300 transition-colors">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-gray-500">Bugünkü Randevular</p>
              <p className="text-3xl font-bold text-gray-900 mt-2">{todayAppointments.length}</p>
            </div>
            <div className="p-3 bg-sky-50 text-sky-600 rounded-xl">
              <Calendar className="w-6 h-6" />
            </div>
          </div>
        </Card>

        <Card className="hover:border-sky-300 transition-colors">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-gray-500">Yaklaşan Randevular</p>
              <p className="text-3xl font-bold text-gray-900 mt-2">{upcomingAppointments.length}</p>
            </div>
            <div className="p-3 bg-emerald-50 text-emerald-600 rounded-xl">
              <CheckCircle className="w-6 h-6" />
            </div>
          </div>
        </Card>

        <Card className="hover:border-sky-300 transition-colors">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-gray-500">Aktif Doktorlar</p>
              <p className="text-3xl font-bold text-gray-900 mt-2">{activeDoctors.length}</p>
            </div>
            <div className="p-3 bg-indigo-50 text-indigo-600 rounded-xl">
              <Stethoscope className="w-6 h-6" />
            </div>
          </div>
        </Card>

        <Card className="hover:border-sky-300 transition-colors">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-gray-500">Aktif Hizmetler</p>
              <p className="text-3xl font-bold text-gray-900 mt-2">{activeServices.length}</p>
            </div>
            <div className="p-3 bg-amber-50 text-amber-600 rounded-xl">
              <Briefcase className="w-6 h-6" />
            </div>
          </div>
        </Card>
      </div>

      {/* Main Feeds */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        <div className="lg:col-span-2 space-y-6">
          <div className="flex items-center justify-between">
            <h3 className="text-lg font-semibold text-gray-900">Bugünün Randevu Akışı</h3>
            <Button variant="ghost" size="sm" onClick={() => navigate('/appointments')}>
              Tümünü Gör <ArrowRight className="w-4 h-4 ml-1" />
            </Button>
          </div>

          <Table
            columns={appointmentColumns}
            data={todayAppointments}
            isLoading={isLoadingAppointments}
            keyExtractor={(item) => item.id}
            emptyMessage="Bugün için planlanmış randevu bulunmuyor."
          />
        </div>

        <div className="space-y-6">
          <h3 className="text-lg font-semibold text-gray-900">Hızlı Kısayollar</h3>
          <Card>
            <div className="space-y-3">
              <Button
                variant="outline"
                className="w-full justify-start text-left py-3"
                onClick={() => navigate('/appointments')}
              >
                <Calendar className="w-4 h-4 mr-2 text-sky-600" />
                Randevuları Yönet
              </Button>
              <Button
                variant="outline"
                className="w-full justify-start text-left py-3"
                onClick={() => navigate('/doctors')}
              >
                <Stethoscope className="w-4 h-4 mr-2 text-indigo-600" />
                Doktor Kadrosu & Çalışma Saatleri
              </Button>
              <Button
                variant="outline"
                className="w-full justify-start text-left py-3"
                onClick={() => navigate('/services')}
              >
                <Briefcase className="w-4 h-4 mr-2 text-amber-600" />
                Klinik Hizmet Kataloğu
              </Button>
              <Button
                variant="outline"
                className="w-full justify-start text-left py-3"
                onClick={() => navigate('/patients')}
              >
                <Users className="w-4 h-4 mr-2 text-emerald-600" />
                Hasta Kayıtları
              </Button>
            </div>
          </Card>
        </div>
      </div>
    </div>
  );
};

import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { Calendar, CalendarPlus, AlertCircle, XCircle } from 'lucide-react';
import { appointmentsApi } from '../../lib/api/appointmentsApi';
import { Appointment, AppointmentStatus } from '../../types';
import { Card } from '../../components/ui/Card';
import { Badge } from '../../components/ui/Badge';
import { Button } from '../../components/ui/Button';
import { Tabs } from '../../components/ui/Tabs';
import { Spinner } from '../../components/ui/Spinner';
import { Modal } from '../../components/ui/Modal';

export const PatientAppointmentsPage: React.FC = () => {
  const navigate = useNavigate();
  const [appointments, setAppointments] = useState<Appointment[]>([]);
  const [activeTab, setActiveTab] = useState<string>('upcoming');
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  const [selectedToCancel, setSelectedToCancel] = useState<Appointment | null>(null);
  const [cancelling, setCancelling] = useState(false);

  const fetchAppointments = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await appointmentsApi.getMyAppointments();
      setAppointments(data);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Randevularınız yüklenirken bir hata oluştu.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchAppointments();
  }, []);

  const handleCancelConfirm = async () => {
    if (!selectedToCancel) return;
    setCancelling(true);
    try {
      await appointmentsApi.cancelAppointment(selectedToCancel.id);
      setSelectedToCancel(null);
      await fetchAppointments();
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Randevu iptal edilirken bir hata oluştu.');
    } finally {
      setCancelling(false);
    }
  };

  const filteredAppointments = appointments.filter((app) => {
    if (activeTab === 'upcoming') {
      return (
        app.status === AppointmentStatus.PENDING ||
        app.status === AppointmentStatus.CONFIRMED
      );
    }
    if (activeTab === 'past') {
      return (
        app.status === AppointmentStatus.COMPLETED ||
        app.status === AppointmentStatus.NO_SHOW
      );
    }
    if (activeTab === 'cancelled') {
      return app.status === AppointmentStatus.CANCELLED;
    }
    return true; // 'all'
  });

  const getStatusBadgeVariant = (status: AppointmentStatus) => {
    switch (status) {
      case AppointmentStatus.CONFIRMED:
        return 'success';
      case AppointmentStatus.PENDING:
        return 'warning';
      case AppointmentStatus.COMPLETED:
        return 'info';
      case AppointmentStatus.CANCELLED:
        return 'danger';
      default:
        return 'default';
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
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <div className="p-3 bg-sky-100 text-sky-700 rounded-xl">
            <Calendar className="w-6 h-6" />
          </div>
          <div>
            <h1 className="text-2xl font-bold text-gray-900">Randevularım</h1>
            <p className="text-sm text-gray-600">Geçmiş ve gelecek randevularınızı takip edin.</p>
          </div>
        </div>

        <Button onClick={() => navigate('/patient/book')} className="inline-flex items-center gap-2">
          <CalendarPlus className="w-4 h-4" />
          Yeni Randevu Al
        </Button>
      </div>

      {error && (
        <div className="p-4 bg-red-50 border border-red-200 rounded-xl flex items-center gap-3 text-red-800 text-sm">
          <AlertCircle className="w-5 h-5 text-red-600 flex-shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* Tabs */}
      <Tabs
        tabs={[
          { id: 'upcoming', label: 'Yaklaşan' },
          { id: 'past', label: 'Geçmiş' },
          { id: 'cancelled', label: 'İptal Edilenler' },
          { id: 'all', label: 'Tümü' },
        ]}
        activeTab={activeTab}
        onChange={setActiveTab}
      />

      {/* Appointment Cards List */}
      {filteredAppointments.length > 0 ? (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {filteredAppointments.map((app) => (
            <Card key={app.id} className="p-5 flex flex-col justify-between">
              <div className="space-y-3">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-semibold px-2.5 py-1 bg-gray-100 text-gray-700 rounded-full">
                    Randevu #{app.id}
                  </span>
                  <Badge variant={getStatusBadgeVariant(app.status)}>{app.status}</Badge>
                </div>

                <div>
                  <h3 className="font-bold text-gray-900">
                    {app.service?.name || 'Diş Hizmeti'}
                  </h3>
                  {app.doctor && (
                    <p className="text-sm text-gray-600 mt-0.5">
                      Dr. {app.doctor.first_name} {app.doctor.last_name} — {app.doctor.specialty}
                    </p>
                  )}
                </div>

                <div className="bg-gray-50 p-3 rounded-lg text-sm text-gray-700 space-y-1">
                  <div className="flex justify-between">
                    <span className="text-gray-500">Tarih:</span>
                    <span className="font-medium">
                      {new Date(app.start_datetime).toLocaleDateString('tr-TR')}
                    </span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-gray-500">Saat:</span>
                    <span className="font-medium">
                      {new Date(app.start_datetime).toLocaleTimeString('tr-TR', {
                        hour: '2-digit',
                        minute: '2-digit',
                      })}
                    </span>
                  </div>
                </div>

                {app.notes && (
                  <p className="text-xs text-gray-500 italic">Not: {app.notes}</p>
                )}
              </div>

              {(app.status === AppointmentStatus.PENDING ||
                app.status === AppointmentStatus.CONFIRMED) && (
                <div className="mt-4 pt-3 border-t border-gray-100 flex justify-end">
                  <Button
                    variant="danger"
                    size="sm"
                    onClick={() => setSelectedToCancel(app)}
                    className="inline-flex items-center gap-1.5"
                  >
                    <XCircle className="w-4 h-4" />
                    Randevuyu İptal Et
                  </Button>
                </div>
              )}
            </Card>
          ))}
        </div>
      ) : (
        <Card className="p-8 text-center text-gray-500">
          <p className="text-sm">Bu kategoride gösterilecek randevu bulunmamaktadır.</p>
        </Card>
      )}

      {/* Cancel Confirmation Modal */}
      {selectedToCancel && (
        <Modal
          isOpen={true}
          onClose={() => setSelectedToCancel(null)}
          title="Randevu İptal Onayı"
        >
          <div className="space-y-4">
            <p className="text-sm text-gray-600">
              <span className="font-semibold text-gray-900">
                {new Date(selectedToCancel.start_datetime).toLocaleDateString('tr-TR')}
              </span>{' '}
              tarihli randevunuzu iptal etmek istediğinizden emin misiniz? Bu işlem geri alınamaz.
            </p>
            <div className="flex justify-end gap-3 pt-2">
              <Button variant="outline" onClick={() => setSelectedToCancel(null)}>
                Vazgeç
              </Button>
              <Button variant="danger" isLoading={cancelling} onClick={handleCancelConfirm}>
                Evet, İptal Et
              </Button>
            </div>
          </div>
        </Modal>
      )}
    </div>
  );
};

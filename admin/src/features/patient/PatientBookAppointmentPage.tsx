import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { CalendarPlus, AlertCircle, CheckCircle2 } from 'lucide-react';
import { patientsApi, SlotInfo } from '../../lib/api/patientsApi';
import { appointmentsApi } from '../../lib/api/appointmentsApi';
import { Doctor, Service } from '../../types';
import { Input } from '../../components/ui/Input';
import { Select } from '../../components/ui/Select';
import { Button } from '../../components/ui/Button';
import { Card } from '../../components/ui/Card';
import { Spinner } from '../../components/ui/Spinner';

export const PatientBookAppointmentPage: React.FC = () => {
  const navigate = useNavigate();

  const [doctors, setDoctors] = useState<Doctor[]>([]);
  const [services, setServices] = useState<Service[]>([]);
  const [selectedDoctorId, setSelectedDoctorId] = useState<string>('');
  const [selectedServiceId, setSelectedServiceId] = useState<string>('');
  const [selectedDate, setSelectedDate] = useState<string>(
    new Date().toISOString().split('T')[0]
  );
  const [availableSlots, setAvailableSlots] = useState<SlotInfo[]>([]);
  const [selectedSlot, setSelectedSlot] = useState<SlotInfo | null>(null);
  const [notes, setNotes] = useState<string>('');

  const [loadingData, setLoadingData] = useState(true);
  const [loadingSlots, setLoadingSlots] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  useEffect(() => {
    const loadInitialData = async () => {
      try {
        const [docsData, servsData] = await Promise.all([
          patientsApi.getMyDoctors(),
          patientsApi.getMyServices(),
        ]);
        setDoctors(docsData);
        setServices(servsData);
        if (docsData.length > 0) setSelectedDoctorId(String(docsData[0].id));
        if (servsData.length > 0) setSelectedServiceId(String(servsData[0].id));
      } catch (err: any) {
        setError(err.response?.data?.detail || 'Doktor ve hizmet bilgileri yüklenemedi.');
      } finally {
        setLoadingData(false);
      }
    };
    loadInitialData();
  }, []);

  useEffect(() => {
    const fetchSlots = async () => {
      if (!selectedDoctorId || !selectedServiceId || !selectedDate) return;
      setLoadingSlots(true);
      setError(null);
      setAvailableSlots([]);
      setSelectedSlot(null);

      try {
        const res = await patientsApi.getMyAvailability(
          Number(selectedDoctorId),
          Number(selectedServiceId),
          selectedDate
        );
        setAvailableSlots(res.slots || []);
      } catch (err: any) {
        setError(err.response?.data?.detail || 'Uygun saatler yüklenemedi.');
      } finally {
        setLoadingSlots(false);
      }
    };
    fetchSlots();
  }, [selectedDoctorId, selectedServiceId, selectedDate]);

  const handleBookingSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedDoctorId || !selectedServiceId || !selectedDate || !selectedSlot) {
      setError('Lütfen tüm seçimleri yapınız ve uygun bir saat dilimi seçiniz.');
      return;
    }

    setError(null);
    setSubmitting(true);

    try {
      await appointmentsApi.createAppointment({
        doctor_id: Number(selectedDoctorId),
        service_id: Number(selectedServiceId),
        start_datetime: selectedSlot.start_datetime,
        notes: notes.trim() || undefined,
      });

      setSuccess('Randevunuz başarıyla oluşturuldu!');
      setTimeout(() => {
        navigate('/patient/appointments');
      }, 1500);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Randevu oluşturulurken bir hata oluştu.');
    } finally {
      setSubmitting(false);
    }
  };

  const formatSlotTime = (isoString: string) => {
    try {
      const dt = new Date(isoString);
      return dt.toLocaleTimeString('tr-TR', { hour: '2-digit', minute: '2-digit' });
    } catch {
      return isoString;
    }
  };

  if (loadingData) {
    return (
      <div className="flex justify-center items-center py-16">
        <Spinner size="lg" />
      </div>
    );
  }

  return (
    <div className="max-w-3xl mx-auto space-y-6">
      <div className="flex items-center gap-3">
        <div className="p-3 bg-sky-100 text-sky-700 rounded-xl">
          <CalendarPlus className="w-6 h-6" />
        </div>
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Randevu Al</h1>
          <p className="text-sm text-gray-600">
            Doktor, hizmet, tarih ve uygun saat dilimi seçerek randevunuzu oluşturun.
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

        <form onSubmit={handleBookingSubmit} className="space-y-6">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <Select
              label="Doktor Seçimi"
              value={selectedDoctorId}
              onChange={(e) => setSelectedDoctorId(e.target.value)}
              options={doctors.map((d) => ({
                value: d.id,
                label: `Dr. ${d.first_name} ${d.last_name} (${d.specialty})`,
              }))}
            />

            <Select
              label="Hizmet Seçimi"
              value={selectedServiceId}
              onChange={(e) => setSelectedServiceId(e.target.value)}
              options={services.map((s) => ({
                value: s.id,
                label: `${s.name} (${s.duration_minutes} dk)`,
              }))}
            />
          </div>

          <Input
            label="Randevu Tarihi"
            type="date"
            required
            value={selectedDate}
            min={new Date().toISOString().split('T')[0]}
            onChange={(e) => setSelectedDate(e.target.value)}
          />

          {/* Time Slots Section */}
          <div className="space-y-2">
            <label className="block text-sm font-medium text-gray-700">
              Uygun Saat Dilimi Seçimi
            </label>

            {loadingSlots ? (
              <div className="py-4 text-center">
                <Spinner size="sm" />
                <span className="ml-2 text-sm text-gray-500">Uygun saatler hesaplanıyor...</span>
              </div>
            ) : availableSlots.length > 0 ? (
              <div className="grid grid-cols-3 sm:grid-cols-4 md:grid-cols-6 gap-2">
                {availableSlots.map((slot) => {
                  const isSelected = selectedSlot?.start_datetime === slot.start_datetime;
                  return (
                    <button
                      key={slot.start_datetime}
                      type="button"
                      onClick={() => setSelectedSlot(slot)}
                      className={`py-2 px-3 rounded-lg border text-sm font-medium transition-colors ${
                        isSelected
                          ? 'bg-sky-600 text-white border-sky-600 shadow-sm'
                          : 'bg-white text-gray-700 border-gray-300 hover:border-sky-500 hover:text-sky-600'
                      }`}
                    >
                      {formatSlotTime(slot.start_datetime)}
                    </button>
                  );
                })}
              </div>
            ) : (
              <p className="text-sm text-gray-500 py-2">
                Bu tarih için uygun randevu saati bulunmuyor.
              </p>
            )}
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Not / Açıklama (İsteğe Bağlı)
            </label>
            <textarea
              rows={3}
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              placeholder="Şikayetinizi veya eklemek istediğiniz notu yazınız..."
              className="w-full px-3 py-2 border border-gray-300 rounded-lg shadow-sm text-sm focus:outline-none focus:ring-2 focus:ring-sky-500 focus:border-sky-500"
            />
          </div>

          <div className="pt-2 flex justify-end gap-3">
            <Button
              type="button"
              variant="outline"
              onClick={() => navigate('/patient')}
            >
              İptal
            </Button>
            <Button
              type="submit"
              isLoading={submitting}
              disabled={!selectedSlot}
            >
              Randevuyu Onayla
            </Button>
          </div>
        </form>
      </Card>
    </div>
  );
};

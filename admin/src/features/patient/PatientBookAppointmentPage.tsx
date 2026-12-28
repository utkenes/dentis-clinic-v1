import React, { useState, useEffect } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { CalendarPlus, AlertCircle, CheckCircle2, Bot } from 'lucide-react';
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
  const [searchParams] = useSearchParams();
  const triageDepartment = searchParams.get('department');
  const triageUrgency = searchParams.get('urgency');
  const triageBadge = searchParams.get('badge');
  const triageSummary = searchParams.get('summary');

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
  const [loadingServices, setLoadingServices] = useState(false);
  const [loadingSlots, setLoadingSlots] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  // 1. Initial Load: Fetch active doctors for patient's clinic & match AI triage specialty if routed from assistant
  useEffect(() => {
    if (triageDepartment && !notes) {
      const prefill = `[AI Triyaj - ${triageBadge || 'Ön Değerlendirme'} (${triageUrgency || '-'}/100) | Önerilen Branş: ${triageDepartment}] ${triageSummary || ''}`.trim();
      setNotes(prefill);
    }
  }, [triageDepartment, triageBadge, triageUrgency, triageSummary]);

  useEffect(() => {
    const loadInitialData = async () => {
      try {
        const docsData = await patientsApi.getMyDoctors();
        setDoctors(docsData);
        if (docsData.length > 0) {
          const deptLower = (triageDepartment || '').toLowerCase();
          const matchedDoc = deptLower
            ? docsData.find((d) => {
                const spec = (d.specialty || '').toLowerCase();
                return spec && (deptLower.includes(spec) || spec.includes(deptLower.split(' ')[0]));
              })
            : undefined;
          setSelectedDoctorId(String((matchedDoc || docsData[0]).id));
        }
      } catch (err: any) {
        setError(err.response?.data?.detail || 'Doktor bilgileri yüklenemedi.');
      } finally {
        setLoadingData(false);
      }
    };
    loadInitialData();
  }, [triageDepartment]);

  // 2. Dependent Load: When selectedDoctorId changes, fetch THAT doctor's active services
  useEffect(() => {
    const fetchDoctorServices = async () => {
      if (!selectedDoctorId) {
        setServices([]);
        setSelectedServiceId('');
        return;
      }

      setLoadingServices(true);
      setSelectedServiceId('');
      setSelectedSlot(null);
      setAvailableSlots([]);

      try {
        const docServices = await patientsApi.getMyDoctorServices(Number(selectedDoctorId));
        setServices(docServices);
        if (docServices.length > 0) {
          setSelectedServiceId(String(docServices[0].id));
        }
      } catch (err: any) {
        setError(err.response?.data?.detail || 'Doktor hizmetleri yüklenemedi.');
      } finally {
        setLoadingServices(false);
      }
    };
    fetchDoctorServices();
  }, [selectedDoctorId]);

  // 3. Load Slots: When Doctor + Service + Date are all valid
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

  const handleDoctorSelect = (doctorIdStr: string) => {
    setSelectedDoctorId(doctorIdStr);
  };

  const handleBookingSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (submitting) return; // double-submit prevention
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
      const msg = err.response?.data?.detail || 'Randevu oluşturulurken bir hata oluştu.';
      setError(msg);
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

  const getDoctorInitials = (firstName: string, lastName: string) => {
    const f = firstName ? firstName[0].toUpperCase() : '';
    const l = lastName ? lastName[0].toUpperCase() : '';
    return `${f}${l}` || 'DR';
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
        {triageDepartment && (
          <div className="mb-6 p-4 bg-sky-50 border border-sky-200 rounded-xl flex items-start gap-3 text-sky-900 text-xs">
            <Bot className="w-5 h-5 text-sky-600 flex-shrink-0 mt-0.5" />
            <div>
              <p className="font-bold text-sm">
                AI Triyaj Öncelikli Randevu Yönlendirmesi ({triageBadge || 'Öncelikli'} • Skor: {triageUrgency}/100)
              </p>
              <p className="mt-0.5 text-sky-800">
                Önerilen uzmanlık branşı (<strong>{triageDepartment}</strong>) için uygun hekim ve ön-değerlendirme özeti randevu notunuza otomatik eklendi.
              </p>
            </div>
          </div>
        )}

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
          {/* Step 1: Doctor Selection - QR Menu Style Vertical Card Stack */}
          <div className="space-y-3">
            <label className="block text-sm font-semibold text-gray-900">
              1. Doktor Seçimi
            </label>

            <div className="flex flex-col space-y-3">
              {doctors.map((doctor) => {
                const isSelected = String(doctor.id) === selectedDoctorId;
                return (
                  <div
                    key={doctor.id}
                    onClick={() => handleDoctorSelect(String(doctor.id))}
                    className={`cursor-pointer rounded-xl p-4 transition-all flex items-center justify-between border ${
                      isSelected
                        ? 'border-2 border-sky-600 bg-sky-50/50 shadow-sm'
                        : 'border-gray-200 hover:border-sky-300 hover:bg-gray-50/50'
                    }`}
                  >
                    <div className="flex items-center gap-4">
                      <div className="w-12 h-12 rounded-full bg-sky-100 text-sky-700 flex items-center justify-center font-bold text-sm flex-shrink-0">
                        {getDoctorInitials(doctor.first_name, doctor.last_name)}
                      </div>
                      <div>
                        <h3 className="font-bold text-gray-900 text-base">
                          Dr. {doctor.first_name} {doctor.last_name}
                        </h3>
                        <p className="text-sm font-medium text-sky-700">{doctor.specialty}</p>
                        {doctor.bio && (
                          <p className="text-xs text-gray-500 mt-1 line-clamp-1">{doctor.bio}</p>
                        )}
                      </div>
                    </div>

                    <div className="flex-shrink-0 ml-4">
                      {isSelected ? (
                        <span className="inline-flex items-center gap-1 text-xs font-semibold px-3 py-1 bg-sky-600 text-white rounded-full shadow-sm">
                          <CheckCircle2 className="w-3.5 h-3.5" /> Seçildi
                        </span>
                      ) : (
                        <span className="w-5 h-5 rounded-full border-2 border-gray-300 block hover:border-sky-400"></span>
                      )}
                    </div>
                  </div>
                );
              })}
            </div>
          </div>

          {/* Step 2 & 3: Service & Date Selection */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 pt-2">
            <div>
              {loadingServices ? (
                <div className="py-4 text-center text-sm text-gray-500">
                  <Spinner size="sm" /> Hizmetler yükleniyor...
                </div>
              ) : services.length > 0 ? (
                <Select
                  label="2. Hizmet Seçimi"
                  value={selectedServiceId}
                  onChange={(e) => {
                    setSelectedServiceId(e.target.value);
                    setSelectedSlot(null);
                  }}
                  options={services.map((s) => ({
                    value: s.id,
                    label: `${s.name} (${s.duration_minutes} dk)`,
                  }))}
                />
              ) : (
                <div className="space-y-1">
                  <label className="block text-sm font-semibold text-gray-900">2. Hizmet Seçimi</label>
                  <p className="text-xs text-amber-800 bg-amber-50 p-3 rounded-xl border border-amber-200 font-medium">
                    Bu doktor için tanımlanmış hizmet bulunmamaktadır.
                  </p>
                </div>
              )}
            </div>

            <Input
              label="3. Randevu Tarihi"
              type="date"
              required
              value={selectedDate}
              min={new Date().toISOString().split('T')[0]}
              onChange={(e) => {
                setSelectedDate(e.target.value);
                setSelectedSlot(null);
              }}
              disabled={services.length === 0}
            />
          </div>

          {/* Step 4: Time Slots Section */}
          <div className="space-y-2 pt-2">
            <label className="block text-sm font-semibold text-gray-900">
              4. Uygun Saat Dilimi Seçimi
            </label>

            {loadingSlots ? (
              <div className="py-6 text-center">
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
                      className={`py-2.5 px-3 rounded-xl border text-sm font-medium transition-colors ${
                        isSelected
                          ? 'bg-sky-600 text-white border-sky-600 shadow-sm font-bold'
                          : 'bg-white text-gray-700 border-gray-300 hover:border-sky-500 hover:text-sky-600'
                      }`}
                    >
                      {formatSlotTime(slot.start_datetime)}
                    </button>
                  );
                })}
              </div>
            ) : (
              <p className="text-sm text-gray-500 py-3 bg-gray-50 p-4 rounded-xl border border-gray-100">
                {services.length === 0
                  ? 'Seçilen doktor için tanımlı hizmet bulunmadığından saat seçilemez.'
                  : 'Bu tarih için uygun randevu saati bulunmuyor.'}
              </p>
            )}
          </div>

          {/* Step 5: Notes & Confirmation */}
          <div className="pt-2">
            <label className="block text-sm font-semibold text-gray-900 mb-1">
              5. Not / Açıklama (İsteğe Bağlı)
            </label>
            <textarea
              rows={3}
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              placeholder="Şikayetinizi veya eklemek istediğiniz notu yazınız..."
              className="w-full px-3 py-2 border border-gray-300 rounded-xl shadow-sm text-sm focus:outline-none focus:ring-2 focus:ring-sky-500 focus:border-sky-500"
            />
          </div>

          <div className="pt-4 flex justify-end gap-3 border-t border-gray-100">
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
              disabled={submitting || !selectedSlot || services.length === 0}
            >
              {submitting ? 'Randevu Oluşturuluyor...' : 'Randevuyu Onayla'}
            </Button>
          </div>
        </form>
      </Card>
    </div>
  );
};

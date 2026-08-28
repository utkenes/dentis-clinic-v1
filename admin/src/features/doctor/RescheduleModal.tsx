import React, { useState, useEffect } from 'react';
import { Clock, AlertCircle } from 'lucide-react';
import { Modal } from '../../components/ui/Modal';
import { Button } from '../../components/ui/Button';
import { Input } from '../../components/ui/Input';
import { Appointment } from '../../types';
import { getDoctorAvailability, rescheduleDoctorAppointment } from '../../lib/api/doctorPortalApi';

interface RescheduleModalProps {
  isOpen: boolean;
  onClose: () => void;
  appointment: Appointment | null;
  onSuccess: () => void;
}

export const RescheduleModal: React.FC<RescheduleModalProps> = ({
  isOpen,
  onClose,
  appointment,
  onSuccess,
}) => {
  const [targetDate, setTargetDate] = useState<string>('');
  const [selectedSlot, setSelectedSlot] = useState<string>('');
  const [reason, setReason] = useState<string>('');
  const [availableSlots, setAvailableSlots] = useState<{ start_datetime: string; end_datetime: string }[]>([]);
  const [isLoadingSlots, setIsLoadingSlots] = useState<boolean>(false);
  const [isSubmitting, setIsSubmitting] = useState<boolean>(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  useEffect(() => {
    if (appointment && isOpen) {
      const today = new Date().toISOString().split('T')[0];
      setTargetDate(today);
      setSelectedSlot('');
      setReason('');
      setErrorMessage(null);
    }
  }, [appointment, isOpen]);

  useEffect(() => {
    if (!targetDate || !appointment) return;

    const fetchSlots = async () => {
      setIsLoadingSlots(true);
      setErrorMessage(null);
      try {
        const res = await getDoctorAvailability({
          service_id: appointment.service_id,
          date: targetDate,
          exclude_appointment_id: appointment.id,
        });
        setAvailableSlots(res.slots || []);
        setSelectedSlot('');
      } catch (err: any) {
        setAvailableSlots([]);
        setErrorMessage(err.response?.data?.detail || 'Müsait randevu saatleri alınamadı.');
      } finally {
        setIsLoadingSlots(false);
      }
    };

    fetchSlots();
  }, [targetDate, appointment]);

  if (!appointment) return null;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedSlot) {
      setErrorMessage('Lütfen uygun bir randevu saati seçiniz.');
      return;
    }

    setIsSubmitting(true);
    setErrorMessage(null);

    try {
      // Extract HH:MM from slot start_datetime ISO string
      const slotTime = new Date(selectedSlot).toTimeString().substring(0, 5);
      await rescheduleDoctorAppointment(appointment.id, {
        date: targetDate,
        start_time: slotTime,
        reason: reason.trim() || undefined,
      });
      onSuccess();
      onClose();
    } catch (err: any) {
      setErrorMessage(err.response?.data?.detail || 'Randevu ertelenirken bir hata oluştu.');
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <Modal isOpen={isOpen} onClose={onClose} title="Randevuyu Erteleni/Yeniden Planla">
      <form onSubmit={handleSubmit} className="space-y-4">
        {errorMessage && (
          <div className="p-3 bg-red-50 border border-red-200 text-red-700 text-sm rounded-lg flex items-center gap-2">
            <AlertCircle className="w-5 h-5 flex-shrink-0" />
            <span>{errorMessage}</span>
          </div>
        )}

        <div className="p-3 bg-gray-50 rounded-lg text-sm space-y-1">
          <p className="font-medium text-gray-900">
            Hasta: {appointment.patient?.first_name} {appointment.patient?.last_name}
          </p>
          <p className="text-gray-600">Hizmet: {appointment.service?.name}</p>
        </div>

        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">Yeni Tarih Seçin</label>
          <div className="relative">
            <Input
              type="date"
              value={targetDate}
              min={new Date().toISOString().split('T')[0]}
              onChange={(e) => setTargetDate(e.target.value)}
              required
            />
          </div>
        </div>

        <div>
          <label className="block text-sm font-medium text-gray-700 mb-2">
            Müsait Randevu Saatleri
          </label>
          {isLoadingSlots ? (
            <div className="py-4 text-center text-sm text-gray-500">Uygun saatler yükleniyor...</div>
          ) : availableSlots.length === 0 ? (
            <div className="p-3 bg-amber-50 border border-amber-200 text-amber-800 text-sm rounded-lg">
              Seçilen tarihte doktor çalışma saati veya boş randevu slotu bulunmamaktadır.
            </div>
          ) : (
            <div className="grid grid-cols-3 sm:grid-cols-4 gap-2 max-h-48 overflow-y-auto p-1">
              {availableSlots.map((slot) => {
                const timeStr = new Date(slot.start_datetime).toTimeString().substring(0, 5);
                const isSelected = selectedSlot === slot.start_datetime;
                return (
                  <button
                    key={slot.start_datetime}
                    type="button"
                    onClick={() => setSelectedSlot(slot.start_datetime)}
                    className={`py-2 px-3 text-xs font-semibold rounded-lg border transition-all ${
                      isSelected
                        ? 'bg-emerald-600 text-white border-emerald-600 shadow-sm'
                        : 'bg-white text-gray-700 border-gray-200 hover:border-emerald-500 hover:text-emerald-700'
                    }`}
                  >
                    <Clock className="w-3 h-3 inline mr-1" />
                    {timeStr}
                  </button>
                );
              })}
            </div>
          )}
        </div>

        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">
            Erteleme Sebebi (Opsiyonel)
          </label>
          <Input
            type="text"
            placeholder="Örn: Program uyuşmazlığı, acil durum vb."
            value={reason}
            onChange={(e) => setReason(e.target.value)}
          />
        </div>

        <div className="flex justify-end gap-3 pt-3 border-t">
          <Button type="button" variant="outline" onClick={onClose} disabled={isSubmitting}>
            İptal
          </Button>
          <Button
            type="submit"
            disabled={isSubmitting || !selectedSlot}
            className="bg-emerald-600 hover:bg-emerald-700 text-white"
          >
            {isSubmitting ? 'Kaydediliyor...' : 'Randevuyu Yeniden Planla'}
          </Button>
        </div>
      </form>
    </Modal>
  );
};

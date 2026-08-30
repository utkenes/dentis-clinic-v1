import React, { useState, useEffect } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { Modal } from '../../components/ui/Modal';
import { Input } from '../../components/ui/Input';
import { Button } from '../../components/ui/Button';
import { getDoctorServices } from '../../lib/api/doctorPortalApi';
import {
  doctorAppointmentsApi,
  PatientSearchResult,
} from '../../lib/api/doctorAppointmentsApi';
import { Search, UserPlus, AlertCircle, CheckCircle2 } from 'lucide-react';

export interface DoctorQuickAppointmentModalProps {
  isOpen: boolean;
  onClose: () => void;
  onSuccess?: () => void;
}

export const DoctorQuickAppointmentModal: React.FC<DoctorQuickAppointmentModalProps> = ({
  isOpen,
  onClose,
  onSuccess,
}) => {
  const queryClient = useQueryClient();

  // Mode: 'search' vs 'quick-create'
  const [patientMode, setPatientMode] = useState<'search' | 'create'>('search');
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedPatient, setSelectedPatient] = useState<PatientSearchResult | null>(null);

  // Quick Create Patient State
  const [newFirstName, setNewFirstName] = useState('');
  const [newLastName, setNewLastName] = useState('');
  const [newPhone, setNewPhone] = useState('');
  const [newEmail, setNewEmail] = useState('');

  // Appointment Details State
  const [selectedServiceId, setSelectedServiceId] = useState<number | null>(null);
  const [appointmentDate, setAppointmentDate] = useState<string>(
    new Date().toISOString().split('T')[0]
  );
  const [selectedSlot, setSelectedSlot] = useState<string | null>(null);
  const [notes, setNotes] = useState('');

  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);

  // Fetch Doctor Services
  const {
    data: services = [],
    isLoading: isLoadingServices,
    isError: isServicesError,
  } = useQuery({
    queryKey: ['doctorServices'],
    queryFn: () => getDoctorServices(),
    enabled: isOpen,
  });

  useEffect(() => {
    if (isOpen && services.length > 0 && !selectedServiceId) {
      setSelectedServiceId(services[0].id);
    }
  }, [isOpen, services, selectedServiceId]);

  // Patient Search Query
  const { data: patientResults = [], isLoading: isSearching } = useQuery({
    queryKey: ['patientSearch', searchQuery],
    queryFn: () => doctorAppointmentsApi.searchPatients(searchQuery),
    enabled: isOpen && patientMode === 'search',
  });

  // Availability Slots Query
  const { data: availableSlots = [], isLoading: isLoadingSlots } = useQuery({
    queryKey: ['doctorAvailability', appointmentDate, selectedServiceId],
    queryFn: () =>
      doctorAppointmentsApi.getDoctorAvailability(appointmentDate, selectedServiceId!),
    enabled: isOpen && !!selectedServiceId && !!appointmentDate,
  });

  // Reset state on open/close
  useEffect(() => {
    if (!isOpen) {
      setPatientMode('search');
      setSearchQuery('');
      setSelectedPatient(null);
      setNewFirstName('');
      setNewLastName('');
      setNewPhone('');
      setNewEmail('');
      setSelectedServiceId(null);
      setSelectedSlot(null);
      setNotes('');
      setErrorMsg(null);
      setSuccessMsg(null);
    }
  }, [isOpen]);

  // Set default service
  useEffect(() => {
    if (services.length > 0 && !selectedServiceId) {
      setSelectedServiceId(services[0].id);
    }
  }, [services, selectedServiceId]);

  // Quick Create Patient Mutation
  const quickCreatePatientMutation = useMutation({
    mutationFn: () =>
      doctorAppointmentsApi.quickCreatePatient({
        first_name: newFirstName,
        last_name: newLastName,
        phone: newPhone,
        email: newEmail.trim() || null,
      }),
    onSuccess: (patient) => {
      setSelectedPatient(patient);
      setPatientMode('search');
      setErrorMsg(null);
    },
    onError: (err: any) => {
      const msg = err.response?.data?.detail || 'Hasta kaydı oluşturulurken hata meydana geldi.';
      setErrorMsg(msg);
    },
  });

  // Create Appointment Mutation
  const createAppointmentMutation = useMutation({
    mutationFn: () => {
      if (!selectedPatient || !selectedServiceId || !selectedSlot) {
        throw new Error('Lütfen hasta, hizmet ve saat seçimini tamamlayınız.');
      }
      return doctorAppointmentsApi.createQuickAppointment({
        patient_id: selectedPatient.id,
        service_id: selectedServiceId,
        date: appointmentDate,
        start_time: selectedSlot,
        notes: notes.trim() || null,
      });
    },
    onSuccess: () => {
      setSuccessMsg('Randevu başarıyla oluşturuldu.');
      queryClient.invalidateQueries({ queryKey: ['doctorAppointments'] });
      queryClient.invalidateQueries({ queryKey: ['doctorDashboard'] });
      onSuccess?.();
      setTimeout(() => {
        onClose();
      }, 1200);
    },
    onError: (err: any) => {
      const msg = err.response?.data?.detail || err.message || 'Randevu oluşturulamadı.';
      setErrorMsg(msg);
    },
  });

  const handleQuickCreateSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!newFirstName || !newLastName || !newPhone) {
      setErrorMsg('Hızlı hasta oluşturmak için Ad, Soyad ve Telefon zorunludur.');
      return;
    }
    setErrorMsg(null);
    quickCreatePatientMutation.mutate();
  };

  const handleAppointmentSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedPatient) {
      setErrorMsg('Lütfen önce bir hasta seçiniz veya hızlı hasta kaydı oluşturunuz.');
      return;
    }
    if (!selectedServiceId) {
      setErrorMsg('Lütfen hizmet seçiniz.');
      return;
    }
    if (!selectedSlot) {
      setErrorMsg('Lütfen randevu saatini seçiniz.');
      return;
    }
    setErrorMsg(null);
    createAppointmentMutation.mutate();
  };

  return (
    <Modal isOpen={isOpen} onClose={onClose} title="Hızlı Randevu Oluştur" maxWidth="lg">
      <div className="space-y-5">
        {errorMsg && (
          <div className="p-3.5 bg-red-50 border border-red-200 text-red-800 text-xs rounded-xl flex items-center gap-2.5">
            <AlertCircle className="w-4 h-4 text-red-600 flex-shrink-0" />
            <span>{errorMsg}</span>
          </div>
        )}

        {successMsg && (
          <div className="p-3.5 bg-emerald-50 border border-emerald-200 text-emerald-800 text-xs rounded-xl flex items-center gap-2.5">
            <CheckCircle2 className="w-4 h-4 text-emerald-600 flex-shrink-0" />
            <span>{successMsg}</span>
          </div>
        )}

        {/* STEP 1: HASTA SEÇİMİ / OLUŞTURMA */}
        <div className="p-4 bg-sky-50/50 border border-sky-100 rounded-2xl space-y-3">
          <div className="flex items-center justify-between">
            <label className="text-xs font-semibold text-sky-900 uppercase tracking-wider">
              1. Hasta Bilgisi
            </label>
            <div className="flex gap-2">
              <button
                type="button"
                onClick={() => setPatientMode('search')}
                className={`text-xs font-medium px-2.5 py-1 rounded-lg transition-colors ${
                  patientMode === 'search'
                    ? 'bg-sky-600 text-white'
                    : 'bg-white text-gray-700 hover:bg-gray-100 border border-gray-200'
                }`}
              >
                Mevcut Hasta Ara
              </button>
              <button
                type="button"
                onClick={() => setPatientMode('create')}
                className={`text-xs font-medium px-2.5 py-1 rounded-lg transition-colors flex items-center gap-1 ${
                  patientMode === 'create'
                    ? 'bg-sky-600 text-white'
                    : 'bg-white text-gray-700 hover:bg-gray-100 border border-gray-200'
                }`}
              >
                <UserPlus className="w-3.5 h-3.5" />
                Hızlı Kayıt
              </button>
            </div>
          </div>

          {selectedPatient ? (
            <div className="p-3 bg-white border border-sky-200 rounded-xl flex items-center justify-between shadow-xs">
              <div>
                <p className="text-sm font-bold text-gray-900">
                  {selectedPatient.first_name} {selectedPatient.last_name}
                </p>
                <p className="text-xs text-gray-500">{selectedPatient.phone} {selectedPatient.email ? `• ${selectedPatient.email}` : ''}</p>
              </div>
              <button
                type="button"
                onClick={() => setSelectedPatient(null)}
                className="text-xs font-medium text-red-600 hover:text-red-700 underline"
              >
                Değiştir
              </button>
            </div>
          ) : patientMode === 'search' ? (
            <div className="space-y-2">
              <div className="relative">
                <Search className="w-4 h-4 text-gray-400 absolute left-3 top-3" />
                <input
                  type="text"
                  className="w-full pl-9 pr-3 py-2 border border-gray-300 rounded-xl text-sm focus:outline-none focus:ring-2 focus:ring-sky-500"
                  placeholder="Hasta adı, soyadı, telefon..."
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                />
              </div>

              {/* Patient Results list */}
              <div className="max-h-44 overflow-y-auto space-y-1 bg-white border border-gray-200 rounded-xl p-1.5 shadow-xs">
                {isSearching ? (
                  <p className="text-xs text-gray-400 p-2 text-center">Aranıyor...</p>
                ) : patientResults.length === 0 ? (
                  <p className="text-xs text-gray-500 p-2 text-center">
                    Arama kriterlerine uygun hasta bulunamadı.
                  </p>
                ) : (
                  patientResults.map((p) => (
                    <div
                      key={p.id}
                      onClick={() => setSelectedPatient(p)}
                      className="p-2 hover:bg-sky-50 rounded-lg cursor-pointer flex items-center justify-between text-xs transition-colors"
                    >
                      <span className="font-semibold text-gray-800">
                        {p.first_name} {p.last_name}
                      </span>
                      <span className="text-gray-500">{p.phone}</span>
                    </div>
                  ))
                )}
              </div>
            </div>
          ) : (
            /* Quick Patient Create Form */
            <form onSubmit={handleQuickCreateSubmit} className="space-y-3 bg-white p-3 border border-sky-200 rounded-xl">
              <div className="grid grid-cols-2 gap-2">
                <Input
                  label="Ad"
                  required
                  value={newFirstName}
                  onChange={(e) => setNewFirstName(e.target.value)}
                  placeholder="Ahmet"
                />
                <Input
                  label="Soyad"
                  required
                  value={newLastName}
                  onChange={(e) => setNewLastName(e.target.value)}
                  placeholder="Kaya"
                />
              </div>
              <div className="grid grid-cols-2 gap-2">
                <Input
                  label="Telefon"
                  required
                  value={newPhone}
                  onChange={(e) => setNewPhone(e.target.value)}
                  placeholder="0532 111 22 33"
                />
                <Input
                  label="E-posta (Opsiyonel)"
                  type="email"
                  value={newEmail}
                  onChange={(e) => setNewEmail(e.target.value)}
                  placeholder="ahmet@example.com"
                />
              </div>
              <div className="flex justify-end pt-1">
                <Button type="submit" size="sm" isLoading={quickCreatePatientMutation.isPending}>
                  Hastayı Oluştur ve Seç
                </Button>
              </div>
            </form>
          )}
        </div>

        {/* STEP 2: HİZMET & TARİH SEÇİMİ */}
        <form onSubmit={handleAppointmentSubmit} className="space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold text-gray-700 mb-1">
                Hizmet Seçimi
              </label>
              <select
                className="w-full px-3 py-2 border border-gray-300 rounded-xl text-sm focus:outline-none focus:ring-2 focus:ring-sky-500 bg-white"
                value={selectedServiceId || ''}
                onChange={(e) => {
                  setSelectedServiceId(Number(e.target.value) || null);
                  setSelectedSlot(null);
                }}
              >
                {isLoadingServices ? (
                  <option value="">Hizmetler yükleniyor...</option>
                ) : isServicesError ? (
                  <option value="">Hizmetler yüklenemedi.</option>
                ) : services.length === 0 ? (
                  <option value="">Bu doktor için aktif hizmet bulunamadı.</option>
                ) : (
                  services.map((svc: any) => (
                    <option key={svc.id} value={svc.id}>
                      {svc.name} ({svc.duration_minutes} dk)
                    </option>
                  ))
                )}
              </select>
            </div>

            <div>
              <label className="block text-xs font-semibold text-gray-700 mb-1">
                Randevu Tarihi
              </label>
              <input
                type="date"
                className="w-full px-3 py-2 border border-gray-300 rounded-xl text-sm focus:outline-none focus:ring-2 focus:ring-sky-500 bg-white"
                value={appointmentDate}
                min={new Date().toISOString().split('T')[0]}
                onChange={(e) => {
                  setAppointmentDate(e.target.value);
                  setSelectedSlot(null);
                }}
              />
            </div>
          </div>

          {/* STEP 3: MÜSAİT SAAT DİLİMLERİ (GRID) */}
          <div className="space-y-2">
            <label className="block text-xs font-semibold text-gray-700">
              Uygun Saat Dilimleri
            </label>
            {isLoadingSlots ? (
              <p className="text-xs text-gray-400">Uygun saatler yükleniyor...</p>
            ) : availableSlots.length === 0 ? (
              <div className="p-3 bg-amber-50 border border-amber-200 text-amber-800 text-xs rounded-xl">
                Seçilen tarihte uygun saat bulunamadı. Lütfen farklı bir tarih seçiniz.
              </div>
            ) : (
              <div className="grid grid-cols-4 sm:grid-cols-6 gap-2 max-h-40 overflow-y-auto p-1">
                {availableSlots.map((slot) => {
                  const isSelected = selectedSlot === slot.start_time;
                  return (
                    <button
                      type="button"
                      key={slot.start_time}
                      onClick={() => setSelectedSlot(slot.start_time)}
                      className={`px-2.5 py-1.5 rounded-xl text-xs font-semibold transition-all border ${
                        isSelected
                          ? 'bg-sky-600 text-white border-sky-600 shadow-xs'
                          : 'bg-white text-gray-700 border-gray-200 hover:border-sky-300 hover:bg-sky-50'
                      }`}
                    >
                      {slot.start_time}
                    </button>
                  );
                })}
              </div>
            )}
          </div>

          {/* STEP 4: NOTLAR */}
          <div>
            <label className="block text-xs font-medium text-gray-700 mb-1">
              Doktor Notu (Opsiyonel)
            </label>
            <textarea
              rows={2}
              className="w-full px-3 py-2 border border-gray-300 rounded-xl text-sm focus:outline-none focus:ring-2 focus:ring-sky-500"
              placeholder="Acil muayene için telefonla randevu oluşturuldu..."
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
            />
          </div>

          <div className="pt-3 border-t border-gray-100 flex justify-end gap-2">
            <Button type="button" variant="secondary" onClick={onClose}>
              İptal
            </Button>
            <Button type="submit" isLoading={createAppointmentMutation.isPending}>
              Randevuyu Onayla ve Oluştur
            </Button>
          </div>
        </form>
      </div>
    </Modal>
  );
};

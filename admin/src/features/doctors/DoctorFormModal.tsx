import React, { useState, useEffect } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { Doctor } from '../../types';
import { doctorsApi } from '../../lib/api/doctorsApi';
import { servicesApi } from '../../lib/api/servicesApi';
import { Modal } from '../../components/ui/Modal';
import { Input } from '../../components/ui/Input';
import { Button } from '../../components/ui/Button';
import { AlertCircle } from 'lucide-react';

export interface DoctorFormModalProps {
  doctor: Doctor | null;
  isOpen: boolean;
  onClose: () => void;
}

export const DoctorFormModal: React.FC<DoctorFormModalProps> = ({ doctor, isOpen, onClose }) => {
  const isEdit = !!doctor;
  const queryClient = useQueryClient();

  const [firstName, setFirstName] = useState('');
  const [lastName, setLastName] = useState('');
  const [specialty, setSpecialty] = useState('');
  const [bio, setBio] = useState('');
  const [selectedServiceIds, setSelectedServiceIds] = useState<number[]>([]);
  const [createDefaultSchedule, setCreateDefaultSchedule] = useState(true);
  const [createLoginAccount, setCreateLoginAccount] = useState(false);
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const { data: allServices = [] } = useQuery({
    queryKey: ['services'],
    queryFn: () => servicesApi.getServices(),
    enabled: isOpen,
  });

  useEffect(() => {
    if (doctor) {
      setFirstName(doctor.first_name || '');
      setLastName(doctor.last_name || '');
      setSpecialty(doctor.specialty || '');
      setBio(doctor.bio || '');
      setSelectedServiceIds(doctor.services ? doctor.services.map((s) => s.id) : []);
    } else {
      setFirstName('');
      setLastName('');
      setSpecialty('');
      setBio('');
      setEmail('');
      setPassword('');
      setSelectedServiceIds([]);
      setCreateDefaultSchedule(true);
      setCreateLoginAccount(false);
    }
    setErrorMsg(null);
  }, [doctor, isOpen]);

  const mutation = useMutation({
    mutationFn: () => {
      if (isEdit && doctor) {
        return doctorsApi.updateDoctor(doctor.id, {
          first_name: firstName,
          last_name: lastName,
          specialty,
          bio,
          service_ids: selectedServiceIds,
        });
      } else {
        return doctorsApi.createDoctor({
          first_name: firstName,
          last_name: lastName,
          specialty,
          bio,
          service_ids: selectedServiceIds,
          create_default_schedule: createDefaultSchedule,
          create_login_account: createLoginAccount,
          email: createLoginAccount ? email : undefined,
          password: createLoginAccount ? password : undefined,
        });
      }
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['doctors'] });
      onClose();
    },
    onError: (err: any) => {
      const msg = err.response?.data?.detail || 'İşlem gerçekleştirilemedi.';
      setErrorMsg(msg);
    },
  });

  const handleToggleService = (serviceId: number) => {
    setSelectedServiceIds((prev) =>
      prev.includes(serviceId) ? prev.filter((id) => id !== serviceId) : [...prev, serviceId]
    );
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!firstName || !lastName || !specialty) {
      setErrorMsg('Lütfen ad, soyad ve uzmanlık alanlarını doldurunuz.');
      return;
    }
    if (!isEdit && createLoginAccount) {
      if (!email.trim() || !password) {
        setErrorMsg('Giriş hesabı oluşturmak için E-posta ve Şifre doldurulmalıdır.');
        return;
      }
    }
    setErrorMsg(null);
    mutation.mutate();
  };

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title={isEdit ? 'Doktor Bilgilerini Düzenle' : 'Yeni Doktor Ekle'}
      maxWidth="md"
    >
      <form onSubmit={handleSubmit} className="space-y-4">
        {errorMsg && (
          <div className="p-3 bg-red-50 border border-red-200 text-red-800 text-xs rounded-xl flex items-center gap-2">
            <AlertCircle className="w-4 h-4 text-red-600 flex-shrink-0" />
            <span>{errorMsg}</span>
          </div>
        )}

        <div className="grid grid-cols-2 gap-3">
          <Input
            label="Ad"
            required
            value={firstName}
            onChange={(e) => setFirstName(e.target.value)}
            placeholder="Selin"
          />
          <Input
            label="Soyad"
            required
            value={lastName}
            onChange={(e) => setLastName(e.target.value)}
            placeholder="Demir"
          />
        </div>

        <Input
          label="Uzmanlık Alanı"
          required
          value={specialty}
          onChange={(e) => setSpecialty(e.target.value)}
          placeholder="Pedodonti & Genel Diş Hekimi"
        />

        <div className="w-full">
          <label className="block text-sm font-medium text-gray-700 mb-1">Biyografi / Açıklama</label>
          <textarea
            rows={2}
            className="w-full px-3 py-2 border border-gray-300 rounded-lg shadow-sm text-sm focus:outline-none focus:ring-2 focus:ring-sky-500 focus:border-sky-500"
            value={bio}
            onChange={(e) => setBio(e.target.value)}
            placeholder="Doktor tecrübesi ve özgeçmiş bilgisi..."
          />
        </div>

        {/* Verdiği Hizmetler Seçimi */}
        <div className="space-y-2 pt-2 border-t border-gray-100">
          <label className="block text-sm font-semibold text-gray-900">
            Verdiği Hizmetler
          </label>
          <div className="max-h-40 overflow-y-auto space-y-1.5 border border-gray-200 p-2.5 rounded-xl bg-gray-50/50">
            {allServices.length === 0 ? (
              <p className="text-xs text-gray-500">Henüz klinik hizmeti eklenmemiş.</p>
            ) : (
              allServices.map((service) => {
                const isChecked = selectedServiceIds.includes(service.id);
                return (
                  <label
                    key={service.id}
                    className="flex items-center gap-2.5 text-xs text-gray-800 cursor-pointer p-1.5 rounded hover:bg-white transition-colors"
                  >
                    <input
                      type="checkbox"
                      checked={isChecked}
                      onChange={() => handleToggleService(service.id)}
                      className="w-4 h-4 text-sky-600 rounded border-gray-300 focus:ring-sky-500"
                    />
                    <span className="font-medium">{service.name} ({service.duration_minutes} dk)</span>
                  </label>
                );
              })
            )}
          </div>
        </div>

        {/* Giriş Hesabı & Varsayılan Çalışma Saatleri (Sadece Yeni Doktor Oluşturulurken) */}
        {!isEdit && (
          <div className="space-y-3 pt-2 border-t border-gray-100">
            <label className="flex items-center gap-2 cursor-pointer text-xs text-gray-800 font-medium">
              <input
                type="checkbox"
                checked={createDefaultSchedule}
                onChange={(e) => setCreateDefaultSchedule(e.target.checked)}
                className="w-4 h-4 text-sky-600 rounded border-gray-300 focus:ring-sky-500"
              />
              <span>Varsayılan çalışma saatlerini oluştur (Pazartesi-Cuma 09:00-17:00)</span>
            </label>

            <label className="flex items-center gap-2 cursor-pointer text-xs text-gray-900 font-semibold">
              <input
                type="checkbox"
                checked={createLoginAccount}
                onChange={(e) => setCreateLoginAccount(e.target.checked)}
                className="w-4 h-4 text-sky-600 rounded border-gray-300 focus:ring-sky-500"
              />
              <span>Doktor Portal Giriş Hesabı Oluştur</span>
            </label>

            {createLoginAccount && (
              <div className="p-3 bg-sky-50/60 border border-sky-200 rounded-xl space-y-3">
                <Input
                  label="Doktor E-posta Adresi"
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="dr.selin@baldental.com"
                />
                <Input
                  label="Giriş Şifresi"
                  type="password"
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="••••••••"
                />
              </div>
            )}
          </div>
        )}

        <div className="pt-4 border-t border-gray-100 flex justify-end gap-2">
          <Button type="button" variant="secondary" onClick={onClose}>
            İptal
          </Button>
          <Button type="submit" isLoading={mutation.isPending}>
            {isEdit ? 'Kaydet' : 'Doktor Oluştur'}
          </Button>
        </div>
      </form>
    </Modal>
  );
};

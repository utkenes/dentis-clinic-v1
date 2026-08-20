import React, { useState, useEffect } from 'react';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { Doctor } from '../../types';
import { doctorsApi } from '../../lib/api/doctorsApi';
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
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  useEffect(() => {
    if (doctor) {
      setFirstName(doctor.first_name || '');
      setLastName(doctor.last_name || '');
      setSpecialty(doctor.specialty || '');
      setBio(doctor.bio || '');
    } else {
      setFirstName('');
      setLastName('');
      setSpecialty('');
      setBio('');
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
        });
      } else {
        return doctorsApi.createDoctor({
          first_name: firstName,
          last_name: lastName,
          specialty,
          bio,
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

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!firstName || !lastName || !specialty) {
      setErrorMsg('Lütfen ad, soyad ve uzmanlık alanlarını doldurunuz.');
      return;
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
            rows={3}
            className="w-full px-3 py-2 border border-gray-300 rounded-lg shadow-sm text-sm focus:outline-none focus:ring-2 focus:ring-sky-500 focus:border-sky-500"
            value={bio}
            onChange={(e) => setBio(e.target.value)}
            placeholder="Doktor tecrübesi ve özgeçmiş bilgisi..."
          />
        </div>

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

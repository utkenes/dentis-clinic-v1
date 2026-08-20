import React, { useState, useEffect } from 'react';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { Service } from '../../types';
import { servicesApi } from '../../lib/api/servicesApi';
import { Modal } from '../../components/ui/Modal';
import { Input } from '../../components/ui/Input';
import { Button } from '../../components/ui/Button';
import { AlertCircle } from 'lucide-react';

export interface ServiceFormModalProps {
  service: Service | null;
  isOpen: boolean;
  onClose: () => void;
}

export const ServiceFormModal: React.FC<ServiceFormModalProps> = ({ service, isOpen, onClose }) => {
  const isEdit = !!service;
  const queryClient = useQueryClient();

  const [name, setName] = useState('');
  const [description, setDescription] = useState('');
  const [durationMinutes, setDurationMinutes] = useState('30');
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  useEffect(() => {
    if (service) {
      setName(service.name || '');
      setDescription(service.description || '');
      setDurationMinutes(String(service.duration_minutes || 30));
    } else {
      setName('');
      setDescription('');
      setDurationMinutes('30');
    }
    setErrorMsg(null);
  }, [service, isOpen]);

  const mutation = useMutation({
    mutationFn: () => {
      const duration = parseInt(durationMinutes, 10);
      if (isEdit && service) {
        return servicesApi.updateService(service.id, {
          name,
          description,
          duration_minutes: duration,
        });
      } else {
        return servicesApi.createService({
          name,
          description,
          duration_minutes: duration,
        });
      }
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['services'] });
      onClose();
    },
    onError: (err: any) => {
      const msg = err.response?.data?.detail || 'İşlem gerçekleştirilemedi.';
      setErrorMsg(msg);
    },
  });

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!name || !durationMinutes) {
      setErrorMsg('Lütfen hizmet adı ve süresini giriniz.');
      return;
    }
    const duration = parseInt(durationMinutes, 10);
    if (isNaN(duration) || duration <= 0) {
      setErrorMsg('Süre dakikası pozitif bir sayı olmalıdır.');
      return;
    }
    setErrorMsg(null);
    mutation.mutate();
  };

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title={isEdit ? 'Hizmet Bilgisini Düzenle' : 'Yeni Hizmet Ekle'}
      maxWidth="md"
    >
      <form onSubmit={handleSubmit} className="space-y-4">
        {errorMsg && (
          <div className="p-3 bg-red-50 border border-red-200 text-red-800 text-xs rounded-xl flex items-center gap-2">
            <AlertCircle className="w-4 h-4 text-red-600 flex-shrink-0" />
            <span>{errorMsg}</span>
          </div>
        )}

        <Input
          label="Hizmet / Tedavi Adı"
          required
          value={name}
          onChange={(e) => setName(e.target.value)}
          placeholder="Diş Muayenesi & Teşhis"
        />

        <Input
          label="Varsayılan İşlem Süresi (Dakika)"
          type="number"
          min="5"
          step="5"
          required
          value={durationMinutes}
          onChange={(e) => setDurationMinutes(e.target.value)}
          placeholder="30"
        />

        <div className="w-full">
          <label className="block text-sm font-medium text-gray-700 mb-1">Açıklama</label>
          <textarea
            rows={3}
            className="w-full px-3 py-2 border border-gray-300 rounded-lg shadow-sm text-sm focus:outline-none focus:ring-2 focus:ring-sky-500 focus:border-sky-500"
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            placeholder="Hizmet detayı ve tedavi kapsamı..."
          />
        </div>

        <div className="pt-4 border-t border-gray-100 flex justify-end gap-2">
          <Button type="button" variant="secondary" onClick={onClose}>
            İptal
          </Button>
          <Button type="submit" isLoading={mutation.isPending}>
            {isEdit ? 'Kaydet' : 'Hizmet Oluştur'}
          </Button>
        </div>
      </form>
    </Modal>
  );
};

import React, { useEffect, useState } from 'react';
import { FileCheck, AlertCircle } from 'lucide-react';
import { Modal } from '../../components/ui/Modal';
import { Button } from '../../components/ui/Button';
import { Select } from '../../components/ui/Select';
import { Spinner } from '../../components/ui/Spinner';
import { ConsentTemplate } from '../../types';
import { getAdminConsentTemplates, assignConsentToPatient } from '../../lib/api/phase13Api';

interface DoctorAssignConsentModalProps {
  isOpen: boolean;
  onClose: () => void;
  patientId: number;
  appointmentId?: number;
  onSuccess: () => void;
}

export const DoctorAssignConsentModal: React.FC<DoctorAssignConsentModalProps> = ({
  isOpen,
  onClose,
  patientId,
  appointmentId,
  onSuccess,
}) => {
  const [templates, setTemplates] = useState<ConsentTemplate[]>([]);
  const [selectedTemplateId, setSelectedTemplateId] = useState<string>('');
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [isSubmitting, setIsSubmitting] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (isOpen) {
      setIsLoading(true);
      setError(null);
      getAdminConsentTemplates(true)
        .then((data) => {
          setTemplates(data);
          if (data.length > 0) setSelectedTemplateId(data[0].id.toString());
        })
        .catch((err) => setError(err.response?.data?.detail || 'Şablonlar yüklenemedi.'))
        .finally(() => setIsLoading(false));
    }
  }, [isOpen]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedTemplateId) return;

    setIsSubmitting(true);
    setError(null);
    try {
      await assignConsentToPatient(patientId, {
        template_id: parseInt(selectedTemplateId, 10),
        appointment_id: appointmentId,
      });
      onSuccess();
      onClose();
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Form ataması yapılamadı.');
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <Modal isOpen={isOpen} onClose={onClose} title="Hastaya Onam Formu Tanımla">
      {isLoading ? (
        <div className="flex justify-center py-6">
          <Spinner />
        </div>
      ) : (
        <form onSubmit={handleSubmit} className="space-y-4">
          {error && (
            <div className="p-3 bg-red-50 text-red-700 text-sm rounded-lg flex items-center gap-2">
              <AlertCircle className="w-4 h-4" />
              <span>{error}</span>
            </div>
          )}

          <div>
            <Select
              label="Onam Formu Şablonu Seçin"
              value={selectedTemplateId}
              onChange={(e) => setSelectedTemplateId(e.target.value)}
              options={templates.map((t) => ({
                value: t.id,
                label: `${t.name} (v${t.version}) - ${t.consent_type}`,
              }))}
            />
          </div>

          <div className="p-3 bg-sky-50 border border-sky-200 rounded-lg text-xs text-sky-800">
            <p className="font-semibold">Bilgilendirme:</p>
            <p>
              Seçilen rıza metninin anlık görüntüsü hastanın onayına sunulacak ve hasta yanıtladığında tarih/saat damgası ile sabitlenecektir.
            </p>
          </div>

          <div className="flex justify-end gap-2 pt-2 border-t">
            <Button type="button" variant="outline" onClick={onClose} disabled={isSubmitting}>
              İptal
            </Button>
            <Button
              type="submit"
              disabled={isSubmitting || !selectedTemplateId}
              className="bg-emerald-600 hover:bg-emerald-700 text-white"
            >
              <FileCheck className="w-4 h-4 mr-1.5" />
              {isSubmitting ? 'Atanıyor...' : 'Formu Hastaya Gönder'}
            </Button>
          </div>
        </form>
      )}
    </Modal>
  );
};

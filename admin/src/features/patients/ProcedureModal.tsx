import React, { useState, useEffect } from 'react';
import { Modal } from '../../components/ui/Modal';
import { Button } from '../../components/ui/Button';
import { Input } from '../../components/ui/Input';
import { Select } from '../../components/ui/Select';
import { ClinicalProcedureCreate, TreatmentPlanItem, Doctor, Service } from '../../types';

interface ProcedureModalProps {
  isOpen: boolean;
  onClose: () => void;
  onSubmit: (data: ClinicalProcedureCreate) => Promise<void>;
  linkedItem?: TreatmentPlanItem | null;
  doctors?: Doctor[];
  services?: Service[];
  isLoading?: boolean;
}

export const ProcedureModal: React.FC<ProcedureModalProps> = ({
  isOpen,
  onClose,
  onSubmit,
  linkedItem,
  doctors = [],
  isLoading = false,
}) => {
  const [procedureName, setProcedureName] = useState<string>('');
  const [toothNumber, setToothNumber] = useState<string>('');
  const [doctorId, setDoctorId] = useState<string>('');
  const [serviceId, setServiceId] = useState<string>('');
  const [notes, setNotes] = useState<string>('');
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (linkedItem) {
      setProcedureName(linkedItem.procedure_name);
      setToothNumber(linkedItem.tooth_number ? linkedItem.tooth_number.toString() : '');
      setServiceId(linkedItem.service_id ? linkedItem.service_id.toString() : '');
    } else {
      setProcedureName('');
      setToothNumber('');
      setServiceId('');
    }
    setDoctorId('');
    setNotes('');
  }, [linkedItem, isOpen]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!procedureName.trim()) return;
    setError(null);

    try {
      await onSubmit({
        treatment_plan_item_id: linkedItem ? linkedItem.id : null,
        procedure_name: procedureName.trim(),
        tooth_number: toothNumber ? Number(toothNumber) : null,
        doctor_id: doctorId ? Number(doctorId) : null,
        service_id: serviceId ? Number(serviceId) : null,
        notes: notes.trim() || null,
      });
      onClose();
    } catch (err: any) {
      setError(err?.response?.data?.detail || err?.message || 'İşlem kaydı oluşturulamadı.');
    }
  };

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title={linkedItem ? `Yapılan İşlem Kaydı: ${linkedItem.procedure_name}` : 'Gerçekleştirilen Klinik İşlem Kaydı'}
    >
      <form onSubmit={handleSubmit} className="space-y-4">
        {error && (
          <div className="bg-rose-50 border border-rose-200 text-rose-700 text-xs p-3 rounded-lg">
            {error}
          </div>
        )}

        {linkedItem && (
          <div className="bg-sky-50 border border-sky-200 p-2.5 rounded-lg text-xs text-sky-900 font-medium">
            Bu işlem kaydı kaydedildiğinde, bağlı tedavi planı adımı da otomatik olarak <strong>TAMAMLANDI (COMPLETED)</strong> durumuna geçirilecektir.
          </div>
        )}

        <div>
          <label className="block text-xs font-semibold text-gray-700 mb-1">Yapılan İşlem Adı</label>
          <Input
            type="text"
            value={procedureName}
            onChange={(e) => setProcedureName(e.target.value)}
            placeholder="Örn: 16 Kompozit Dolgu Uygulaması"
            required
          />
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <div>
            <label className="block text-xs font-semibold text-gray-700 mb-1">Diş Numarası (FDI)</label>
            <Input
              type="number"
              value={toothNumber}
              onChange={(e) => setToothNumber(e.target.value)}
              placeholder="Örn: 16"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-gray-700 mb-1">Uygulayan Hekim</label>
            <Select
              value={doctorId}
              onChange={(e) => setDoctorId(e.target.value)}
              options={[
                { value: '', label: 'Hekim Seçin (Opsiyonel)' },
                ...doctors.map((d) => ({ value: d.id.toString(), label: `Dt. ${d.first_name} ${d.last_name}` })),
              ]}
            />
          </div>
        </div>

        <div>
          <label className="block text-xs font-semibold text-gray-700 mb-1">İşlem Detayı / Klinik Notlar</label>
          <textarea
            value={notes}
            onChange={(e) => setNotes(e.target.value)}
            rows={3}
            className="w-full text-xs rounded-lg border-gray-300 focus:border-sky-500 focus:ring-sky-500 p-2 border"
            placeholder="Kullanılan materyaller, anestezi miktarı veya işlem sonrası tavsiyeler..."
          />
        </div>

        <div className="flex justify-end gap-2 pt-2 border-t">
          <Button variant="outline" type="button" onClick={onClose} disabled={isLoading}>
            İptal
          </Button>
          <Button variant="primary" type="submit" isLoading={isLoading}>
            İşlemi Kaydet & Geçmişe Ekle
          </Button>
        </div>
      </form>
    </Modal>
  );
};

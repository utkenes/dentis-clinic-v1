import React, { useState, useEffect } from 'react';
import { Modal } from '../../components/ui/Modal';
import { Button } from '../../components/ui/Button';
import { Input } from '../../components/ui/Input';
import { labsApi } from '../../lib/api/labsApi';
import { DentalLabResponse } from '../../types';
import { ShieldAlert } from 'lucide-react';

interface DoctorLabJobModalProps {
  isOpen: boolean;
  onClose: () => void;
  patientId: number;
  patientName: string;
  onSuccess: () => void;
}

export const DoctorLabJobModal: React.FC<DoctorLabJobModalProps> = ({
  isOpen,
  onClose,
  patientId,
  patientName,
  onSuccess,
}) => {
  const [labs, setLabs] = useState<DentalLabResponse[]>([]);
  const [selectedLabId, setSelectedLabId] = useState<number | ''>('');
  const [jobType, setJobType] = useState<string>('Zirkonyum Kuron');
  const [toothNumbers, setToothNumbers] = useState<string>('#16');
  const [shadeColor, setShadeColor] = useState<string>('A2');
  const [dueDate, setDueDate] = useState<string>(
    new Date(Date.now() + 7 * 24 * 60 * 60 * 1000).toISOString().split('T')[0]
  );
  const [notes, setNotes] = useState<string>('Kapanış uyumu kontrol edilsin');

  const [loadingLabs, setLoadingLabs] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (isOpen) {
      setLoadingLabs(true);
      setError(null);
      labsApi
        .getDentalLabs(true)
        .then((res) => {
          setLabs(res);
          if (res.length > 0) setSelectedLabId(res[0].id);
        })
        .catch(() => setLabs([]))
        .finally(() => setLoadingLabs(false));
    }
  }, [isOpen]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedLabId) {
      setError('Lütfen geçerli bir dental laboratuvar seçiniz.');
      return;
    }

    setSubmitting(true);
    setError(null);
    try {
      await labsApi.createDoctorLabJob({
        dental_lab_id: Number(selectedLabId),
        patient_id: patientId,
        restoration_type: jobType,
        tooth_numbers: toothNumbers,
        shade_color: shadeColor,
        target_delivery_date: dueDate,
        instructions: notes,
      } as any);
      onSuccess();
      onClose();
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Laboratuvar siparişi oluşturulamadı.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <Modal isOpen={isOpen} onClose={onClose} title={`Laboratuvara Gönder / Lab İşi — ${patientName}`}>
      <form onSubmit={handleSubmit} className="space-y-4">
        {error && (
          <div className="p-3 bg-red-50 border border-red-200 text-red-700 text-xs rounded-lg flex items-center gap-2">
            <ShieldAlert className="w-4 h-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        {loadingLabs ? (
          <div className="py-6 text-center text-xs text-gray-500">Laboratuvarlar yükleniyor...</div>
        ) : (
          <>
            <div>
              <label className="block text-xs font-semibold text-gray-700 mb-1">Anlaşmalı Dental Laboratuvar *</label>
              <select
                className="w-full rounded-lg border border-gray-300 p-2 text-xs bg-white focus:ring-2 focus:ring-emerald-500"
                value={selectedLabId}
                onChange={(e) => setSelectedLabId(e.target.value ? Number(e.target.value) : '')}
                required
              >
                <option value="">-- Laboratuvar Seçiniz --</option>
                {labs.map((lab) => (
                  <option key={lab.id} value={lab.id}>
                    {lab.name} ({lab.phone || 'Aktif Lab'})
                  </option>
                ))}
              </select>
            </div>

            <div className="grid grid-cols-2 gap-3">
              <Input
                label="Restorasyon / Protez Tipi *"
                type="text"
                placeholder="Örn: Zirkonyum Kuron, Porselen Köprü"
                value={jobType}
                onChange={(e) => setJobType(e.target.value)}
                required
              />
              <Input
                label="Diş Numarası / Bölge *"
                type="text"
                placeholder="Örn: #16, #17, #21-#23"
                value={toothNumbers}
                onChange={(e) => setToothNumbers(e.target.value)}
                required
              />
            </div>

            <div className="grid grid-cols-2 gap-3">
              <Input
                label="Renk / Skala (Shade Color)"
                type="text"
                placeholder="Örn: A1, A2, A3, B1, Vita 3D"
                value={shadeColor}
                onChange={(e) => setShadeColor(e.target.value)}
              />
              <Input
                label="Hedef Teslim Tarihi *"
                type="date"
                value={dueDate}
                onChange={(e) => setDueDate(e.target.value)}
                required
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-gray-700 mb-1">Laboratuvar Talimatı & Özel Notlar</label>
              <textarea
                className="w-full rounded-lg border border-gray-300 p-2 text-xs min-h-[70px] focus:ring-2 focus:ring-emerald-500"
                value={notes}
                onChange={(e) => setNotes(e.target.value)}
                placeholder="Laboratuvardan istenen özel marjin, estetik detaylar veya provaya ilişkin talimatlar..."
              />
            </div>

            <div className="flex justify-end gap-2 pt-2 border-t border-gray-100">
              <Button type="button" variant="outline" onClick={onClose} size="sm">
                İptal
              </Button>
              <Button type="submit" disabled={submitting} className="bg-emerald-600 hover:bg-emerald-700 text-white" size="sm">
                {submitting ? 'Gönderiliyor...' : 'Laboratuvara Gönder & İş Oluştur'}
              </Button>
            </div>
          </>
        )}
      </form>
    </Modal>
  );
};

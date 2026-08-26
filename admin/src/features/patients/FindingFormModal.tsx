import React, { useState, useEffect } from 'react';
import { Modal } from '../../components/ui/Modal';
import { Button } from '../../components/ui/Button';
import { Select } from '../../components/ui/Select';
import { Input } from '../../components/ui/Input';
import { ToothFindingCreate, FindingType, ToothSurface } from '../../types/clinical';
import { getFindingLabel } from './OdontogramChart';

interface FindingFormModalProps {
  isOpen: boolean;
  onClose: () => void;
  onSubmit: (data: ToothFindingCreate) => Promise<void>;
  initialToothNumber?: number;
  isLoading?: boolean;
}

const FINDING_OPTIONS: { value: FindingType; label: string }[] = [
  { value: 'caries', label: getFindingLabel('caries') },
  { value: 'filling', label: getFindingLabel('filling') },
  { value: 'crown', label: getFindingLabel('crown') },
  { value: 'implant', label: getFindingLabel('implant') },
  { value: 'missing', label: getFindingLabel('missing') },
  { value: 'extraction_required', label: getFindingLabel('extraction_required') },
  { value: 'root_canal', label: getFindingLabel('root_canal') },
  { value: 'bridge', label: getFindingLabel('bridge') },
  { value: 'fracture', label: getFindingLabel('fracture') },
  { value: 'periodontal_issue', label: getFindingLabel('periodontal_issue') },
  { value: 'healthy', label: getFindingLabel('healthy') },
  { value: 'other', label: getFindingLabel('other') },
];

const SURFACE_OPTIONS: { value: ToothSurface; label: string }[] = [
  { value: 'mesial', label: 'Mesial (M - Ön)' },
  { value: 'distal', label: 'Distal (D - Arka)' },
  { value: 'occlusal', label: 'Occlusal (O - Çiğneme Yüzeyi)' },
  { value: 'buccal', label: 'Buccal (B - Yanak Yüzeyi)' },
  { value: 'lingual', label: 'Lingual (L - Dil Yüzeyi)' },
  { value: 'facial', label: 'Facial (F - Yüz Yüzeyi)' },
  { value: 'incisal', label: 'Incisal (I - Kesici Kenar)' },
];

export const FindingFormModal: React.FC<FindingFormModalProps> = ({
  isOpen,
  onClose,
  onSubmit,
  initialToothNumber = 16,
  isLoading = false,
}) => {
  const [toothNumber, setToothNumber] = useState<number>(initialToothNumber);
  const [findingType, setFindingType] = useState<FindingType>('caries');
  const [surface, setSurface] = useState<ToothSurface | ''>('');
  const [notes, setNotes] = useState<string>('');
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (initialToothNumber) {
      setToothNumber(initialToothNumber);
    }
  }, [initialToothNumber]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);

    try {
      await onSubmit({
        tooth_number: Number(toothNumber),
        finding_type: findingType,
        surface: surface ? (surface as ToothSurface) : null,
        notes: notes.trim() || null,
      });
      onClose();
    } catch (err: any) {
      setError(err?.response?.data?.detail || err?.message || 'Bulgu kaydedilirken bir hata oluştu.');
    }
  };

  return (
    <Modal isOpen={isOpen} onClose={onClose} title={`Diş #${toothNumber} - Yeni Bulgu Kaydı`}>
      <form onSubmit={handleSubmit} className="space-y-4">
        {error && (
          <div className="bg-rose-50 border border-rose-200 text-rose-700 text-xs p-3 rounded-lg">
            {error}
          </div>
        )}

        <div>
          <label className="block text-xs font-semibold text-gray-700 mb-1">Diş Numarası (FDI)</label>
          <Input
            type="number"
            value={toothNumber}
            onChange={(e) => setToothNumber(Number(e.target.value))}
            required
            min={11}
            max={85}
          />
        </div>

        <div>
          <label className="block text-xs font-semibold text-gray-700 mb-1">Bulgu Tipi</label>
          <Select
            value={findingType}
            onChange={(e) => setFindingType(e.target.value as FindingType)}
            options={FINDING_OPTIONS}
          />
        </div>

        <div>
          <label className="block text-xs font-semibold text-gray-700 mb-1">Diş Yüzeyi (İsteğe Bağlı)</label>
          <Select
            value={surface}
            onChange={(e) => setSurface(e.target.value as ToothSurface | '')}
            options={[{ value: '', label: 'Yüzey Belirtilmedi' }, ...SURFACE_OPTIONS]}
          />
        </div>

        <div>
          <label className="block text-xs font-semibold text-gray-700 mb-1">Açıklama / Klinik Notlar</label>
          <textarea
            value={notes}
            onChange={(e) => setNotes(e.target.value)}
            rows={3}
            className="w-full text-xs rounded-lg border-gray-300 focus:border-sky-500 focus:ring-sky-500 p-2 border"
            placeholder="Örn: 2mm derin çürük, anestezi gerektirebilir."
          />
        </div>

        <div className="flex justify-end gap-2 pt-2 border-t">
          <Button variant="outline" type="button" onClick={onClose} disabled={isLoading}>
            İptal
          </Button>
          <Button variant="primary" type="submit" isLoading={isLoading}>
            Bulguyu Kaydet
          </Button>
        </div>
      </form>
    </Modal>
  );
};

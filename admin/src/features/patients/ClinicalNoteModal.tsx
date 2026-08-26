import React, { useState, useEffect } from 'react';
import { Modal } from '../../components/ui/Modal';
import { Button } from '../../components/ui/Button';
import { Select } from '../../components/ui/Select';
import { ClinicalNoteCreate, ClinicalNoteType, ClinicalNote } from '../../types/clinical';

interface ClinicalNoteModalProps {
  isOpen: boolean;
  onClose: () => void;
  onSubmit: (data: ClinicalNoteCreate) => Promise<void>;
  editingNote?: ClinicalNote | null;
  isLoading?: boolean;
}

const NOTE_TYPE_OPTIONS: { value: ClinicalNoteType; label: string }[] = [
  { value: 'GENERAL', label: 'Genel Not (GENERAL)' },
  { value: 'EXAMINATION', label: 'Muayene Notu (EXAMINATION)' },
  { value: 'DIAGNOSIS', label: 'Teşhis / Anamnez (DIAGNOSIS)' },
  { value: 'TREATMENT', label: 'Tedavi Notu (TREATMENT)' },
  { value: 'FOLLOW_UP', label: 'Kontrol / Takip (FOLLOW_UP)' },
];

export const ClinicalNoteModal: React.FC<ClinicalNoteModalProps> = ({
  isOpen,
  onClose,
  onSubmit,
  editingNote,
  isLoading = false,
}) => {
  const [noteType, setNoteType] = useState<ClinicalNoteType>('GENERAL');
  const [content, setContent] = useState<string>('');
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (editingNote) {
      setNoteType(editingNote.note_type);
      setContent(editingNote.content);
    } else {
      setNoteType('GENERAL');
      setContent('');
    }
  }, [editingNote, isOpen]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!content.trim()) return;
    setError(null);

    try {
      await onSubmit({
        note_type: noteType,
        content: content.trim(),
      });
      onClose();
    } catch (err: any) {
      setError(err?.response?.data?.detail || err?.message || 'Klinik not kaydedilemedi.');
    }
  };

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title={editingNote ? 'Klinik Notu Düzenle' : 'Yeni Klinik Not Ekle'}
    >
      <form onSubmit={handleSubmit} className="space-y-4">
        {error && (
          <div className="bg-rose-50 border border-rose-200 text-rose-700 text-xs p-3 rounded-lg">
            {error}
          </div>
        )}

        <div>
          <label className="block text-xs font-semibold text-gray-700 mb-1">Not Tipi</label>
          <Select
            value={noteType}
            onChange={(e) => setNoteType(e.target.value as ClinicalNoteType)}
            options={NOTE_TYPE_OPTIONS}
          />
        </div>

        <div>
          <label className="block text-xs font-semibold text-gray-700 mb-1">Not İçeriği</label>
          <textarea
            value={content}
            onChange={(e) => setContent(e.target.value)}
            rows={5}
            required
            className="w-full text-xs rounded-lg border-gray-300 focus:border-sky-500 focus:ring-sky-500 p-2 border"
            placeholder="Hasta şikayeti, klinik gözlemler veya kontrol talimatları..."
          />
        </div>

        <div className="flex justify-end gap-2 pt-2 border-t">
          <Button variant="outline" type="button" onClick={onClose} disabled={isLoading}>
            İptal
          </Button>
          <Button variant="primary" type="submit" isLoading={isLoading}>
            Kaydet
          </Button>
        </div>
      </form>
    </Modal>
  );
};

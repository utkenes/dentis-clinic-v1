import React, { useState } from 'react';
import { Upload, AlertCircle } from 'lucide-react';
import { Modal } from '../../components/ui/Modal';
import { Button } from '../../components/ui/Button';
import { Input } from '../../components/ui/Input';
import { Select } from '../../components/ui/Select';
import { uploadDoctorClinicalDocument } from '../../lib/api/phase13Api';

interface DoctorDocumentUploadModalProps {
  isOpen: boolean;
  onClose: () => void;
  patientId: number;
  appointmentId?: number;
  onSuccess: () => void;
}

export const DoctorDocumentUploadModal: React.FC<DoctorDocumentUploadModalProps> = ({
  isOpen,
  onClose,
  patientId,
  appointmentId,
  onSuccess,
}) => {
  const [file, setFile] = useState<File | null>(null);
  const [documentType, setDocumentType] = useState<string>('PANORAMIC_XRAY');
  const [title, setTitle] = useState<string>('');
  const [description, setDescription] = useState<string>('');
  const [toothNumber, setToothNumber] = useState<string>('');
  const [patientVisible, setPatientVisible] = useState<boolean>(false); // Directive: default False
  const [isSubmitting, setIsSubmitting] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!file || !title.trim()) {
      setError('Lütfen dosya seçiniz ve belge başlığı giriniz.');
      return;
    }

    setIsSubmitting(true);
    setError(null);

    const formData = new FormData();
    formData.append('file', file);
    formData.append('document_type', documentType);
    formData.append('title', title.trim());
    if (description.trim()) formData.append('description', description.trim());
    if (appointmentId) formData.append('appointment_id', appointmentId.toString());
    formData.append('patient_visible', patientVisible ? 'true' : 'false');
    if (toothNumber.trim()) formData.append('tooth_number', toothNumber.trim());

    try {
      await uploadDoctorClinicalDocument(patientId, formData);
      onSuccess();
      onClose();
      setFile(null);
      setTitle('');
      setDescription('');
      setToothNumber('');
      setPatientVisible(false);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Belge yüklenirken bir hata oluştu.');
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <Modal isOpen={isOpen} onClose={onClose} title="Klinik Belge & Röntgen Yükle">
      <form onSubmit={handleSubmit} className="space-y-4">
        {error && (
          <div className="p-3 bg-red-50 border border-red-200 text-red-700 text-sm rounded-lg flex items-center gap-2">
            <AlertCircle className="w-5 h-5 flex-shrink-0" />
            <span>{error}</span>
          </div>
        )}

        <div>
          <label className="block text-xs font-semibold text-gray-700 mb-1">Dosya Seçin (JPEG, PNG, WEBP, PDF - Max 15MB)</label>
          <input
            type="file"
            accept=".jpg,.jpeg,.png,.webp,.pdf,image/jpeg,image/png,image/webp,application/pdf"
            onChange={(e) => {
              if (e.target.files && e.target.files[0]) {
                const selected = e.target.files[0];
                setFile(selected);
                if (!title) setTitle(selected.name);
              }
            }}
            className="w-full text-xs text-gray-500 file:mr-3 file:py-2 file:px-4 file:rounded-lg file:border-0 file:text-xs file:font-semibold file:bg-sky-50 file:text-sky-700 hover:file:bg-sky-100"
            required
          />
        </div>

        <div>
          <Select
            label="Belge Türü"
            value={documentType}
            onChange={(e) => setDocumentType(e.target.value)}
            options={[
              { value: 'PANORAMIC_XRAY', label: 'Panoramik Röntgen' },
              { value: 'PERIAPICAL_XRAY', label: 'Periapikal Röntgen' },
              { value: 'BITEWING_XRAY', label: 'Bite-Wing Röntgen' },
              { value: 'CBCT', label: 'Tomografi / CBCT' },
              { value: 'INTRAORAL_PHOTO', label: 'Ağız İçi Fotoğraf' },
              { value: 'EXTRAORAL_PHOTO', label: 'Ağız Dışı Fotoğraf' },
              { value: 'LAB_REPORT', label: 'Laboratuvar Raporu' },
              { value: 'MEDICAL_REPORT', label: 'Medikal Rapor' },
              { value: 'REFERRAL', label: 'Sevk Belgesi' },
              { value: 'PRESCRIPTION_DOCUMENT', label: 'Reçete Belgesi' },
              { value: 'CONSENT_DOCUMENT', label: 'İmzalı Onam Belgesi' },
              { value: 'OTHER', label: 'Diğer' },
            ]}
          />
        </div>

        <Input
          label="Belge Başlığı"
          type="text"
          placeholder="Örn: Sol Alt Azı Röntgeni"
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          required
        />

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <Input
            label="İlgili Diş No (Opsiyonel)"
            type="text"
            placeholder="Örn: 46"
            value={toothNumber}
            onChange={(e) => setToothNumber(e.target.value)}
          />

          <div>
            <label className="block text-xs font-semibold text-gray-700 mb-1">Hastaya Görünürlük</label>
            <label className="flex items-center gap-2 p-2 bg-gray-50 border rounded-lg cursor-pointer text-xs font-semibold">
              <input
                type="checkbox"
                checked={patientVisible}
                onChange={(e) => setPatientVisible(e.target.checked)}
                className="w-4 h-4 text-sky-600 rounded"
              />
              <span>Hasta Portalında Görünsün</span>
            </label>
          </div>
        </div>

        <div>
          <label className="block text-xs font-semibold text-gray-700 mb-1">Açıklama (Opsiyonel)</label>
          <textarea
            className="w-full rounded-lg border p-2 text-sm min-h-[60px]"
            placeholder="Belge ile ilgili ek notlar..."
            value={description}
            onChange={(e) => setDescription(e.target.value)}
          />
        </div>

        <div className="flex justify-end gap-2 pt-3 border-t">
          <Button type="button" variant="outline" onClick={onClose} disabled={isSubmitting}>
            İptal
          </Button>
          <Button type="submit" disabled={isSubmitting || !file} className="bg-sky-600 hover:bg-sky-700 text-white">
            <Upload className="w-4 h-4 mr-1.5" />
            {isSubmitting ? 'Yükleniyor...' : 'Belgeyi Yükle'}
          </Button>
        </div>
      </form>
    </Modal>
  );
};

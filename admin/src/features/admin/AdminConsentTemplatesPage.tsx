import React, { useEffect, useState } from 'react';
import { Plus, Edit2, Power, AlertCircle } from 'lucide-react';
import { Card } from '../../components/ui/Card';
import { Badge } from '../../components/ui/Badge';
import { Button } from '../../components/ui/Button';
import { Input } from '../../components/ui/Input';
import { Select } from '../../components/ui/Select';
import { Modal } from '../../components/ui/Modal';
import { Spinner } from '../../components/ui/Spinner';
import { ConsentTemplate, ConsentType } from '../../types';
import {
  getAdminConsentTemplates,
  createAdminConsentTemplate,
  updateAdminConsentTemplate,
  deactivateAdminConsentTemplate,
} from '../../lib/api/phase13Api';

export const AdminConsentTemplatesPage: React.FC = () => {
  const [templates, setTemplates] = useState<ConsentTemplate[]>([]);
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  // Modal states
  const [isModalOpen, setIsModalOpen] = useState<boolean>(false);
  const [editingTemplate, setEditingTemplate] = useState<ConsentTemplate | null>(null);

  const [name, setName] = useState<string>('');
  const [consentType, setConsentType] = useState<ConsentType>(ConsentType.GENERAL_TREATMENT_CONSENT);
  const [content, setContent] = useState<string>('');
  const [isSubmitting, setIsSubmitting] = useState<boolean>(false);
  const [modalError, setModalError] = useState<string | null>(null);

  const fetchTemplates = async () => {
    setIsLoading(true);
    setError(null);
    try {
      const data = await getAdminConsentTemplates(false);
      setTemplates(data);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Onam şablonları yüklenemedi.');
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchTemplates();
  }, []);

  const openCreateModal = () => {
    setEditingTemplate(null);
    setName('');
    setConsentType(ConsentType.GENERAL_TREATMENT_CONSENT);
    setContent('');
    setModalError(null);
    setIsModalOpen(true);
  };

  const openEditModal = (tpl: ConsentTemplate) => {
    setEditingTemplate(tpl);
    setName(tpl.name);
    setConsentType(tpl.consent_type);
    setContent(tpl.content);
    setModalError(null);
    setIsModalOpen(true);
  };

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!name.trim() || !content.trim()) return;

    setIsSubmitting(true);
    setModalError(null);

    try {
      if (editingTemplate) {
        await updateAdminConsentTemplate(editingTemplate.id, {
          name: name.trim(),
          content: content.trim(),
        });
      } else {
        await createAdminConsentTemplate({
          name: name.trim(),
          consent_type: consentType,
          content: content.trim(),
        });
      }
      setIsModalOpen(false);
      await fetchTemplates();
    } catch (err: any) {
      setModalError(err.response?.data?.detail || 'Şablon kaydedilemedi.');
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleDeactivate = async (id: number) => {
    if (!window.confirm('Bu şablonu pasife almak istediğinize emin misiniz?')) return;
    try {
      await deactivateAdminConsentTemplate(id);
      await fetchTemplates();
    } catch (err: any) {
      alert(err.response?.data?.detail || 'Şablon pasife alınamadı.');
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Onam & Rıza Formu Şablon Yönetimi</h1>
          <p className="text-sm text-gray-500">
            Klinik işlemlerinde hastaların onayına sunulacak dijital onam formlarını yönetin.
          </p>
        </div>
        <Button onClick={openCreateModal} className="bg-sky-600 hover:bg-sky-700 text-white">
          <Plus className="w-4 h-4 mr-2" /> Yeni Şablon Ekle
        </Button>
      </div>

      {isLoading ? (
        <div className="flex justify-center py-12">
          <Spinner size="lg" />
        </div>
      ) : error ? (
        <div className="p-4 bg-red-50 text-red-700 rounded-xl">{error}</div>
      ) : templates.length === 0 ? (
        <Card className="p-12 text-center text-gray-500">
          Kayıtlı onam formu şablonu bulunmamaktadır.
        </Card>
      ) : (
        <div className="space-y-3">
          {templates.map((tpl) => (
            <Card key={tpl.id} className="p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4 border">
              <div className="space-y-1">
                <div className="flex items-center gap-3">
                  <Badge variant={tpl.is_active ? 'success' : 'default'}>
                    {tpl.is_active ? 'Aktif' : 'Pasif'}
                  </Badge>
                  <span className="text-xs font-semibold text-sky-700">Versiyon: v{tpl.version}</span>
                  <Badge variant="info">{tpl.consent_type}</Badge>
                </div>
                <h3 className="text-base font-bold text-gray-900 mt-1">{tpl.name}</h3>
                <p className="text-xs text-gray-500 line-clamp-2 max-w-2xl">{tpl.content}</p>
              </div>

              <div className="flex items-center gap-2 self-start sm:self-center">
                <Button variant="outline" size="sm" onClick={() => openEditModal(tpl)}>
                  <Edit2 className="w-4 h-4 mr-1" /> Düzenle
                </Button>
                {tpl.is_active && (
                  <Button
                    variant="outline"
                    size="sm"
                    className="text-rose-600 border-rose-200 hover:bg-rose-50"
                    onClick={() => handleDeactivate(tpl.id)}
                  >
                    <Power className="w-4 h-4 mr-1" /> Pasife Al
                  </Button>
                )}
              </div>
            </Card>
          ))}
        </div>
      )}

      {/* Create / Edit Modal */}
      <Modal
        isOpen={isModalOpen}
        onClose={() => setIsModalOpen(false)}
        title={editingTemplate ? `Rıza Şablonu Düzenle (v${editingTemplate.version})` : 'Yeni Rıza Şablonu Oluştur'}
      >
        <form onSubmit={handleSave} className="space-y-4">
          {modalError && (
            <div className="p-3 bg-red-50 text-red-700 text-sm rounded-lg flex items-center gap-2">
              <AlertCircle className="w-4 h-4" />
              <span>{modalError}</span>
            </div>
          )}

          <Input
            label="Şablon Adı"
            type="text"
            placeholder="Örn: Diş Çekimi Aydınlatılmış Onam Formu"
            value={name}
            onChange={(e) => setName(e.target.value)}
            required
          />

          {!editingTemplate && (
            <Select
              label="Onam Türü"
              value={consentType}
              onChange={(e) => setConsentType(e.target.value as ConsentType)}
              options={[
                { value: ConsentType.GENERAL_TREATMENT_CONSENT, label: 'Genel Tedavi Onamı' },
                { value: ConsentType.EXTRACTION_CONSENT, label: 'Diş Çekimi Onamı' },
                { value: ConsentType.IMPLANT_CONSENT, label: 'İmplant Tedavisi Onamı' },
                { value: ConsentType.SURGERY_CONSENT, label: 'Cerrahi Operasyon Onamı' },
                { value: ConsentType.ROOT_CANAL_CONSENT, label: 'Kanal Tedavisi Onamı' },
                { value: ConsentType.ORTHODONTIC_CONSENT, label: 'Ortodonti Onamı' },
                { value: ConsentType.DATA_PRIVACY_CONSENT, label: 'KVKK / Veri Gizliliği Onamı' },
                { value: ConsentType.PHOTO_CONSENT, label: 'Fotoğraf & Görüntü İzin Onamı' },
                { value: ConsentType.CUSTOM, label: 'Özel / Diğer Onam' },
              ]}
            />
          )}

          <div>
            <label className="block text-xs font-semibold text-gray-700 mb-1">Onam Metni</label>
            <textarea
              className="w-full rounded-lg border p-3 text-sm min-h-[150px] font-mono"
              placeholder="Hastanın okuyup onaylayacağı tam yasal onam metnini yazınız..."
              value={content}
              onChange={(e) => setContent(e.target.value)}
              required
            />
            {editingTemplate && (
              <p className="text-[11px] text-amber-700 mt-1">
                ⚠️ Metinde değişiklik yapıldığında şablon versiyonu otomatik artırılacak (v{editingTemplate.version + 1}), önceki imzalanmış onamlar orijinal metni koruyacaktır.
              </p>
            )}
          </div>

          <div className="flex justify-end gap-2 pt-2 border-t">
            <Button type="button" variant="outline" onClick={() => setIsModalOpen(false)} disabled={isSubmitting}>
              İptal
            </Button>
            <Button type="submit" disabled={isSubmitting} className="bg-sky-600 hover:bg-sky-700 text-white">
              {isSubmitting ? 'Kaydediliyor...' : 'Şablonu Kaydet'}
            </Button>
          </div>
        </form>
      </Modal>
    </div>
  );
};

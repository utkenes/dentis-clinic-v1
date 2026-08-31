import React, { useState, useEffect } from 'react';
import { BookOpen, Plus, AlertCircle, Edit, Trash2 } from 'lucide-react';
import { instructionsApi } from '../../lib/api/instructionsApi';
import { InstructionTemplateResponse } from '../../types';
import { Badge } from '../../components/ui/Badge';

export const AdminInstructionTemplatesPage: React.FC = () => {
  const [templates, setTemplates] = useState<InstructionTemplateResponse[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [isModalOpen, setIsModalOpen] = useState(false);
  const [editingTemplate, setEditingTemplate] = useState<InstructionTemplateResponse | null>(null);
  const [title, setTitle] = useState('');
  const [procedureType, setProcedureType] = useState('');
  const [content, setContent] = useState('');
  const [saving, setSaving] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);

  const fetchTemplates = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await instructionsApi.getAdminTemplates(false);
      setTemplates(data);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Şablonlar yüklenemedi.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchTemplates();
  }, []);

  const handleOpenNew = () => {
    setEditingTemplate(null);
    setTitle('');
    setProcedureType('');
    setContent('');
    setFormError(null);
    setIsModalOpen(true);
  };

  const handleOpenEdit = (t: InstructionTemplateResponse) => {
    setEditingTemplate(t);
    setTitle(t.title);
    setProcedureType(t.procedure_type || '');
    setContent(t.content);
    setFormError(null);
    setIsModalOpen(true);
  };

  const handleDelete = async (tmplId: number) => {
    if (!window.confirm('Bu şablonu pasife almak istediğinize emin misiniz?')) return;
    try {
      await instructionsApi.deleteTemplate(tmplId);
      fetchTemplates();
    } catch (err: any) {
      alert(err.response?.data?.detail || 'Şablon silinemedi.');
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!title.trim() || !content.trim()) return;
    setSaving(true);
    setFormError(null);

    try {
      if (editingTemplate) {
        await instructionsApi.updateTemplate(editingTemplate.id, {
          title: title.trim(),
          procedure_type: procedureType || undefined,
          content: content.trim(),
        });
      } else {
        await instructionsApi.createTemplate({
          title: title.trim(),
          procedure_type: procedureType || undefined,
          content: content.trim(),
        });
      }
      setIsModalOpen(false);
      fetchTemplates();
    } catch (err: any) {
      setFormError(err.response?.data?.detail || 'Şablon kaydedilemedi.');
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="p-6 max-w-7xl mx-auto space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 flex items-center gap-2">
            <BookOpen className="w-6 h-6 text-emerald-600" />
            Bakım Talimatı Şablon Kütüphanesi
          </h1>
          <p className="text-sm text-gray-500">Doktorların hastalara atayabileceği standart bakım rehberleri.</p>
        </div>
        <button
          onClick={handleOpenNew}
          className="inline-flex items-center justify-center gap-2 px-4 py-2 bg-emerald-600 hover:bg-emerald-700 text-white font-medium rounded-lg text-sm transition-colors shadow-sm"
        >
          <Plus className="w-4 h-4" />
          Şablon Ekle
        </button>
      </div>

      {loading ? (
        <div className="flex items-center justify-center p-12">
          <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-emerald-600" />
        </div>
      ) : error ? (
        <div className="p-4 bg-red-50 text-red-700 rounded-lg flex items-center justify-between">
          <div className="flex items-center gap-2">
            <AlertCircle className="w-5 h-5 text-red-500" />
            <span>{error}</span>
          </div>
          <button onClick={fetchTemplates} className="px-3 py-1 bg-red-100 hover:bg-red-200 rounded text-sm font-medium">
            Tekrar Dene
          </button>
        </div>
      ) : templates.length === 0 ? (
        <div className="text-center py-12 bg-gray-50 rounded-xl border border-dashed border-gray-300">
          <BookOpen className="w-12 h-12 text-gray-400 mx-auto mb-3" />
          <h4 className="text-base font-medium text-gray-900">Şablon bulunamadı</h4>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {templates.map((t) => (
            <div key={t.id} className="bg-white border border-gray-200 rounded-xl p-5 shadow-sm space-y-3 flex flex-col justify-between">
              <div className="space-y-2">
                <div className="flex items-center justify-between">
                  <h3 className="font-bold text-base text-gray-900">{t.title}</h3>
                  <Badge variant={t.is_active ? 'success' : 'default'}>
                    {t.is_active ? 'Aktif' : 'Pasif'}
                  </Badge>
                </div>
                {t.procedure_type && (
                  <span className="text-xs font-semibold px-2 py-0.5 bg-emerald-50 text-emerald-700 rounded border border-emerald-100 inline-block">
                    İşlem Türü: {t.procedure_type}
                  </span>
                )}
                <div className="text-sm bg-gray-50 p-3 rounded-lg text-gray-700 whitespace-pre-wrap border border-gray-100 font-sans">
                  {t.content}
                </div>
              </div>

              <div className="pt-3 border-t border-gray-100 flex items-center justify-between">
                <button
                  onClick={() => handleOpenEdit(t)}
                  className="text-xs text-blue-600 hover:text-blue-700 font-medium flex items-center gap-1"
                >
                  <Edit className="w-3.5 h-3.5" /> Düzenle
                </button>
                {t.is_active && (
                  <button
                    onClick={() => handleDelete(t.id)}
                    className="text-xs text-red-600 hover:text-red-700 font-medium flex items-center gap-1"
                  >
                    <Trash2 className="w-3.5 h-3.5" /> Pasife Al
                  </button>
                )}
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Template Form Modal */}
      {isModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">
          <div className="bg-white rounded-2xl max-w-lg w-full p-6 space-y-4">
            <h3 className="text-lg font-bold text-gray-900">
              {editingTemplate ? 'Bakım Talimatı Şablonunu Düzenle' : 'Yeni Bakım Talimatı Şablonu'}
            </h3>

            {formError && (
              <div className="p-3 bg-red-50 text-red-700 text-sm rounded-lg flex items-center gap-2">
                <AlertCircle className="w-4 h-4 text-red-500" />
                <span>{formError}</span>
              </div>
            )}

            <form onSubmit={handleSubmit} className="space-y-3">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Şablon Başlığı *</label>
                <input
                  type="text"
                  value={title}
                  onChange={(e) => setTitle(e.target.value)}
                  required
                  placeholder="ör. Cerrahi Çekim Sonrası Bakım"
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm"
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">İşlem Türü Kodu (Opsiyonel)</label>
                <input
                  type="text"
                  value={procedureType}
                  onChange={(e) => setProcedureType(e.target.value)}
                  placeholder="ör. EXTRACTION, IMPLANT, ENDO"
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm"
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Şablon Metni *</label>
                <textarea
                  value={content}
                  onChange={(e) => setContent(e.target.value)}
                  rows={5}
                  required
                  placeholder="1. Tamponu 30 dakika ısırınız. 2. İlk 24 saat çalkalama yapmayınız..."
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm font-sans"
                />
              </div>

              <div className="flex justify-end gap-3 pt-3 border-t border-gray-200">
                <button
                  type="button"
                  onClick={() => setIsModalOpen(false)}
                  className="px-4 py-2 border border-gray-300 text-gray-700 rounded-lg text-sm hover:bg-gray-50"
                >
                  İptal
                </button>
                <button
                  type="submit"
                  disabled={saving}
                  className="px-4 py-2 bg-emerald-600 text-white rounded-lg text-sm font-medium hover:bg-emerald-700 disabled:opacity-50"
                >
                  {saving ? 'Kaydediliyor...' : 'Kaydet'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};

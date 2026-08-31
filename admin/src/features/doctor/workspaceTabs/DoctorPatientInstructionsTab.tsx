import React, { useState, useEffect } from 'react';
import { FileCheck, Plus, AlertCircle, BookOpen } from 'lucide-react';
import { instructionsApi } from '../../../lib/api/instructionsApi';
import { PatientInstructionResponse, InstructionTemplateResponse } from '../../../types';

interface Props {
  patientId: number;
}

export const DoctorPatientInstructionsTab: React.FC<Props> = ({ patientId }) => {
  const [instructions, setInstructions] = useState<PatientInstructionResponse[]>([]);
  const [templates, setTemplates] = useState<InstructionTemplateResponse[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Form state
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [selectedTemplateId, setSelectedTemplateId] = useState<number | ''>('');
  const [title, setTitle] = useState('');
  const [content, setContent] = useState('');
  const [saving, setSaving] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);

  const fetchData = async () => {
    setLoading(true);
    setError(null);
    try {
      const [insts, tmpls] = await Promise.all([
        instructionsApi.getDoctorPatientInstructions(patientId),
        instructionsApi.getDoctorTemplates(),
      ]);
      setInstructions(insts);
      setTemplates(tmpls);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Bakım talimatları yüklenemedi.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, [patientId]);

  const handleTemplateSelect = (tmplIdStr: string) => {
    const tmplId = tmplIdStr ? Number(tmplIdStr) : '';
    setSelectedTemplateId(tmplId);
    if (tmplId) {
      const tmpl = templates.find((t) => t.id === tmplId);
      if (tmpl) {
        setTitle(tmpl.title);
        setContent(tmpl.content);
      }
    }
  };

  const handleOpenModal = () => {
    setSelectedTemplateId('');
    setTitle('');
    setContent('');
    setFormError(null);
    setIsModalOpen(true);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setFormError(null);

    if (!title.trim() || !content.trim()) {
      setFormError('Başlık ve talimat metni zorunludur.');
      return;
    }

    setSaving(true);
    try {
      await instructionsApi.issueInstruction(patientId, {
        template_id: selectedTemplateId ? Number(selectedTemplateId) : undefined,
        title: title.trim(),
        content_snapshot: content.trim(),
      });
      setIsModalOpen(false);
      fetchData();
    } catch (err: any) {
      setFormError(err.response?.data?.detail || 'Talimat hastaya tanımlanamadı.');
    } finally {
      setSaving(false);
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center p-8">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600" />
      </div>
    );
  }

  if (error) {
    return (
      <div className="p-4 bg-red-50 text-red-700 rounded-lg flex items-center justify-between">
        <div className="flex items-center gap-2">
          <AlertCircle className="w-5 h-5 text-red-500" />
          <span>{error}</span>
        </div>
        <button onClick={fetchData} className="px-3 py-1 bg-red-100 hover:bg-red-200 rounded text-sm font-medium">
          Tekrar Dene
        </button>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h3 className="text-lg font-semibold text-gray-900 flex items-center gap-2">
            <FileCheck className="w-5 h-5 text-emerald-600" />
            Tedavi Sonrası Bakım Talimatları
          </h3>
          <p className="text-sm text-gray-500">Hastaya operasyon/tedavi sonrası verilen rehberler.</p>
        </div>
        <button
          onClick={handleOpenModal}
          className="inline-flex items-center justify-center gap-2 px-4 py-2 bg-emerald-600 hover:bg-emerald-700 text-white font-medium rounded-lg text-sm transition-colors"
        >
          <Plus className="w-4 h-4" />
          Talimat Tanımla
        </button>
      </div>

      {instructions.length === 0 ? (
        <div className="text-center py-12 bg-gray-50 rounded-xl border border-dashed border-gray-300">
          <BookOpen className="w-12 h-12 text-gray-400 mx-auto mb-3" />
          <h4 className="text-base font-medium text-gray-900">Tanımlı talimat bulunamadı</h4>
          <p className="text-sm text-gray-500 mt-1">Bu hastaya henüz operasyon sonrası talimat verilmemiş.</p>
        </div>
      ) : (
        <div className="space-y-4">
          {instructions.map((inst) => (
            <div key={inst.id} className="bg-white border border-gray-200 rounded-xl p-5 shadow-sm space-y-3">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 border-b border-gray-100 pb-2">
                <h4 className="text-base font-bold text-gray-900">{inst.title}</h4>
                <span className="text-xs text-gray-500">
                  Verilme Tarihi: {new Date(inst.issued_at).toLocaleDateString('tr-TR')}
                </span>
              </div>
              <div className="bg-gray-50 p-4 rounded-lg text-sm text-gray-800 whitespace-pre-wrap font-sans leading-relaxed border border-gray-100">
                {inst.content_snapshot}
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Instruction Form Modal */}
      {isModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">
          <div className="bg-white rounded-2xl max-w-xl w-full p-6 space-y-5">
            <h3 className="text-lg font-bold text-gray-900">Hastaya Bakım Talimatı Tanımla</h3>

            {formError && (
              <div className="p-3 bg-red-50 text-red-700 text-sm rounded-lg flex items-center gap-2">
                <AlertCircle className="w-4 h-4 text-red-500" />
                <span>{formError}</span>
              </div>
            )}

            <form onSubmit={handleSubmit} className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Şablondan Seç (Opsiyonel)</label>
                <select
                  value={selectedTemplateId}
                  onChange={(e) => handleTemplateSelect(e.target.value)}
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm bg-white"
                >
                  <option value="">-- Özel Metin Yaz --</option>
                  {templates.map((t) => (
                    <option key={t.id} value={t.id}>
                      {t.title} {t.procedure_type ? `(${t.procedure_type})` : ''}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Başlık</label>
                <input
                  type="text"
                  value={title}
                  onChange={(e) => setTitle(e.target.value)}
                  required
                  placeholder="Ör. Çekim Sonrası Bakım Rehberi"
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm"
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Talimat İçeriği (Snapshot)</label>
                <textarea
                  value={content}
                  onChange={(e) => setContent(e.target.value)}
                  rows={6}
                  required
                  placeholder="Hastanın uyması gereken adımlar..."
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm font-sans"
                />
              </div>

              <div className="flex justify-end gap-3 pt-4 border-t border-gray-200">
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
                  {saving ? 'Kaydediliyor...' : 'Hastaya Tanımla'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};

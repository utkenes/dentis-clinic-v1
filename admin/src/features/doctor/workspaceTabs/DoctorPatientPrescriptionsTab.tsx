import React, { useState, useEffect } from 'react';
import { Pill, Plus, CheckCircle, XCircle, AlertCircle, ShieldAlert, ShieldCheck } from 'lucide-react';
import { prescriptionsApi } from '../../../lib/api/prescriptionsApi';
import {
  aiClinicalApi,
  PrescriptionSafetyCheckResponse,
} from '../../../lib/api/aiClinicalApi';
import { PrescriptionResponse, PrescriptionStatus, PrescriptionItemInput } from '../../../types';
import { Badge } from '../../../components/ui/Badge';

const DENTAL_QUICK_DRUGS = [
  { medication_name: 'Amoksisilin+Klavulanat', dosage: '1000 mg', frequency: '2x1 (12 saatte bir)', duration: '5 gün', instructions: 'Tok karnına' },
  { medication_name: 'Klindamisin', dosage: '300 mg', frequency: '3x1 (8 saatte bir)', duration: '5 gün', instructions: 'Bol su ile' },
  { medication_name: 'İbuprofen', dosage: '400 mg', frequency: '3x1', duration: '3 gün', instructions: 'Tok karnına' },
  { medication_name: 'Parasetamol', dosage: '500 mg', frequency: '3x1', duration: '3 gün', instructions: 'Ağrı halinde' },
  { medication_name: 'Klorheksidin Gargara', dosage: '%0.12', frequency: '2x1', duration: '7 gün', instructions: 'Fırçalamadan 30 dk sonra' },
];

interface Props {
  patientId: number;
}

export const DoctorPatientPrescriptionsTab: React.FC<Props> = ({ patientId }) => {
  const [prescriptions, setPrescriptions] = useState<PrescriptionResponse[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Form modal
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [editingRx, setEditingRx] = useState<PrescriptionResponse | null>(null);
  const [notes, setNotes] = useState('');
  const [items, setItems] = useState<PrescriptionItemInput[]>([
    { medication_name: '', dosage: '', route: 'oral', frequency: '2x daily', duration: '5 days', instructions: '' }
  ]);
  const [saving, setSaving] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);
  const [checkingSafety, setCheckingSafety] = useState(false);
  const [safetyReport, setSafetyReport] = useState<PrescriptionSafetyCheckResponse | null>(null);

  const fetchPrescriptions = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await prescriptionsApi.getDoctorPatientPrescriptions(patientId);
      setPrescriptions(data);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Reçeteler yüklenirken hata oluştu.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchPrescriptions();
  }, [patientId]);

  const handleOpenNew = () => {
    setEditingRx(null);
    setNotes('');
    setItems([{ medication_name: '', dosage: '', route: 'oral', frequency: '2x daily', duration: '5 days', instructions: '' }]);
    setFormError(null);
    setSafetyReport(null);
    setIsModalOpen(true);
  };

  const handleOpenEdit = (rx: PrescriptionResponse) => {
    if (rx.status !== PrescriptionStatus.DRAFT) return;
    setEditingRx(rx);
    setNotes(rx.notes || '');
    setItems(
      rx.items.length > 0
        ? rx.items.map(i => ({
            medication_name: i.medication_name,
            dosage: i.dosage,
            route: i.route || 'oral',
            frequency: i.frequency,
            duration: i.duration,
            instructions: i.instructions || '',
            sort_order: i.sort_order,
          }))
        : [{ medication_name: '', dosage: '', route: 'oral', frequency: '2x daily', duration: '5 days', instructions: '' }]
    );
    setFormError(null);
    setSafetyReport(null);
    setIsModalOpen(true);
  };

  const handleRunAiSafetyCheck = async (overrideItems?: PrescriptionItemInput[]) => {
    const source = overrideItems || items;
    const medList = source
      .map((i) => `${i.medication_name} ${i.dosage}`.trim())
      .filter((m) => m.length > 1);
    if (medList.length === 0) {
      setFormError('AI güvenlik taraması için en az bir ilaç adı giriniz.');
      return;
    }
    setFormError(null);
    setCheckingSafety(true);
    try {
      const rep = await aiClinicalApi.checkPrescriptionSafety(patientId, medList);
      setSafetyReport(rep);
    } catch (err: any) {
      setFormError(err.response?.data?.detail || 'AI ilaç güvenlik kontrolü yapılamadı.');
    } finally {
      setCheckingSafety(false);
    }
  };

  const handleApplyQuickDrug = (preset: (typeof DENTAL_QUICK_DRUGS)[number]) => {
    const emptyIdx = items.findIndex((i) => !i.medication_name.trim());
    const nextRow: PrescriptionItemInput = {
      medication_name: preset.medication_name,
      dosage: preset.dosage,
      route: 'oral',
      frequency: preset.frequency,
      duration: preset.duration,
      instructions: preset.instructions,
    };
    const next =
      emptyIdx >= 0
        ? items.map((row, idx) => (idx === emptyIdx ? nextRow : row))
        : [...items, nextRow];
    setItems(next);
    handleRunAiSafetyCheck(next);
  };

  const handleReplaceWithSafeAlternative = (flaggedMedName: string, alternativeStr: string) => {
    const cleaned = alternativeStr.split('veya')[0].split('(')[0].trim();
    const parts = cleaned.split(/\s+/);
    const altName = parts[0] || cleaned;
    const altDosage = parts.slice(1).join(' ') || '500 mg';

    const next = items.map((row) => {
      const combined = `${row.medication_name} ${row.dosage}`.trim().toLowerCase();
      if (
        combined === flaggedMedName.toLowerCase() ||
        flaggedMedName.toLowerCase().includes(row.medication_name.trim().toLowerCase())
      ) {
        return {
          ...row,
          medication_name: altName,
          dosage: altDosage,
        };
      }
      return row;
    });
    setItems(next);
    handleRunAiSafetyCheck(next);
  };

  const handleAddItemRow = () => {
    setItems([...items, { medication_name: '', dosage: '', route: 'oral', frequency: '2x daily', duration: '5 days', instructions: '' }]);
  };

  const handleRemoveItemRow = (index: number) => {
    if (items.length <= 1) return;
    setItems(items.filter((_, i) => i !== index));
  };

  const handleItemChange = (index: number, field: keyof PrescriptionItemInput, value: string) => {
    const next = [...items];
    next[index] = { ...next[index], [field]: value };
    setItems(next);
  };

  const handleSubmitSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setFormError(null);

    const validItems = items.filter(i => i.medication_name.trim() && i.dosage.trim());
    if (validItems.length === 0) {
      setFormError('En az bir geçerli ilaç adı ve dozu girmelisiniz.');
      return;
    }

    setSaving(true);
    try {
      if (editingRx) {
        await prescriptionsApi.updateDraft(editingRx.id, { notes, items: validItems });
      } else {
        await prescriptionsApi.createDraft(patientId, { notes, items: validItems });
      }
      setIsModalOpen(false);
      fetchPrescriptions();
    } catch (err: any) {
      setFormError(err.response?.data?.detail || 'Reçete kaydedilemedi.');
    } finally {
      setSaving(false);
    }
  };

  const handleIssue = async (rxId: number) => {
    if (!window.confirm('Bu reçeteyi resmileştirmek istediğinize emin misiniz? Resmileşen reçete değiştirilemez.')) return;
    try {
      await prescriptionsApi.issuePrescription(rxId);
      fetchPrescriptions();
    } catch (err: any) {
      alert(err.response?.data?.detail || 'Reçete resmileştirilemedi.');
    }
  };

  const handleCancel = async (rxId: number) => {
    if (!window.confirm('Bu reçeteyi iptal etmek istediğinize emin misiniz?')) return;
    try {
      await prescriptionsApi.cancelPrescription(rxId);
      fetchPrescriptions();
    } catch (err: any) {
      alert(err.response?.data?.detail || 'Reçete iptal edilemedi.');
    }
  };

  const getStatusBadge = (status: PrescriptionStatus) => {
    switch (status) {
      case PrescriptionStatus.DRAFT:
        return <Badge variant="warning">Taslak (DRAFT)</Badge>;
      case PrescriptionStatus.ISSUED:
        return <Badge variant="success">Resmileşti (ISSUED)</Badge>;
      case PrescriptionStatus.CANCELLED:
        return <Badge variant="danger">İptal Edildi</Badge>;
      default:
        return <Badge variant="default">{status}</Badge>;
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
        <button onClick={fetchPrescriptions} className="px-3 py-1 bg-red-100 hover:bg-red-200 rounded text-sm font-medium">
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
            <Pill className="w-5 h-5 text-blue-600" />
            Hasta Reçeteleri
          </h3>
          <p className="text-sm text-gray-500">Hastaya yazılan reçeteleri ve ilaç detaylarını yönetin.</p>
        </div>
        <button
          onClick={handleOpenNew}
          className="inline-flex items-center justify-center gap-2 px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white font-medium rounded-lg text-sm transition-colors"
        >
          <Plus className="w-4 h-4" />
          Yeni Reçete Yaz
        </button>
      </div>

      {prescriptions.length === 0 ? (
        <div className="text-center py-12 bg-gray-50 rounded-xl border border-dashed border-gray-300">
          <Pill className="w-12 h-12 text-gray-400 mx-auto mb-3" />
          <h4 className="text-base font-medium text-gray-900">Kayıtlı reçete bulunamadı</h4>
          <p className="text-sm text-gray-500 mt-1">Bu hasta için henüz reçete yazılmamış.</p>
        </div>
      ) : (
        <div className="space-y-4">
          {prescriptions.map((rx) => (
            <div key={rx.id} className="bg-white border border-gray-200 rounded-xl p-5 shadow-sm space-y-4">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 border-b border-gray-100 pb-3">
                <div className="flex items-center gap-3">
                  <span className="font-mono text-xs font-semibold px-2.5 py-1 bg-gray-100 text-gray-700 rounded-md">
                    #RX-{rx.id}
                  </span>
                  {getStatusBadge(rx.status)}
                  <span className="text-xs text-gray-400">
                    Oluşturulma: {new Date(rx.created_at).toLocaleDateString('tr-TR')}
                  </span>
                </div>
                <div className="flex items-center gap-2">
                  {rx.status === PrescriptionStatus.DRAFT && (
                    <>
                      <button
                        onClick={() => handleOpenEdit(rx)}
                        className="px-3 py-1.5 text-xs font-medium bg-gray-100 hover:bg-gray-200 text-gray-700 rounded-md"
                      >
                        Düzenle
                      </button>
                      <button
                        onClick={() => handleIssue(rx.id)}
                        className="px-3 py-1.5 text-xs font-medium bg-emerald-600 hover:bg-emerald-700 text-white rounded-md flex items-center gap-1"
                      >
                        <CheckCircle className="w-3.5 h-3.5" />
                        Resmileştir (ISSUED)
                      </button>
                      <button
                        onClick={() => handleCancel(rx.id)}
                        className="px-3 py-1.5 text-xs font-medium bg-red-50 hover:bg-red-100 text-red-600 rounded-md flex items-center gap-1"
                      >
                        <XCircle className="w-3.5 h-3.5" />
                        İptal Et
                      </button>
                    </>
                  )}
                  {rx.status === PrescriptionStatus.ISSUED && (
                    <span className="text-xs text-emerald-600 font-medium flex items-center gap-1">
                      <CheckCircle className="w-4 h-4" />
                      {rx.issued_at ? new Date(rx.issued_at).toLocaleDateString('tr-TR') : ''} Tarihinde Onaylandı
                    </span>
                  )}
                </div>
              </div>

              {rx.notes && (
                <div className="text-sm bg-blue-50/50 p-3 rounded-lg text-blue-900 border border-blue-100">
                  <strong>Doktor Notu:</strong> {rx.notes}
                </div>
              )}

              <div className="divide-y divide-gray-100 border border-gray-100 rounded-lg overflow-hidden">
                <div className="bg-gray-50 px-4 py-2 text-xs font-semibold text-gray-500 grid grid-cols-12 gap-2">
                  <span className="col-span-4">İlaç Adı</span>
                  <span className="col-span-2">Doz</span>
                  <span className="col-span-2">Kullanım</span>
                  <span className="col-span-2">Süre</span>
                  <span className="col-span-2">Talimat</span>
                </div>
                {rx.items.map((item) => (
                  <div key={item.id} className="px-4 py-2.5 text-sm text-gray-800 grid grid-cols-12 gap-2 items-center">
                    <span className="col-span-4 font-medium text-gray-900">{item.medication_name}</span>
                    <span className="col-span-2 text-gray-600">{item.dosage}</span>
                    <span className="col-span-2 text-gray-600">{item.frequency}</span>
                    <span className="col-span-2 text-gray-600">{item.duration}</span>
                    <span className="col-span-2 text-gray-500 italic text-xs">{item.instructions || '-'}</span>
                  </div>
                ))}
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Prescription Form Modal */}
      {isModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">
          <div className="bg-white rounded-2xl max-w-2xl w-full p-6 space-y-5 max-h-[90vh] overflow-y-auto">
            <h3 className="text-lg font-bold text-gray-900">
              {editingRx ? 'Reçete Taslağını Düzenle' : 'Yeni Reçete Oluştur'}
            </h3>

            {formError && (
              <div className="p-3 bg-red-50 text-red-700 text-sm rounded-lg flex items-center gap-2">
                <AlertCircle className="w-4 h-4 text-red-500" />
                <span>{formError}</span>
              </div>
            )}

            <form onSubmit={handleSubmitSave} className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Genel Notlar / Teşhis</label>
                <textarea
                  value={notes}
                  onChange={(e) => setNotes(e.target.value)}
                  rows={2}
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm focus:ring-2 focus:ring-blue-500"
                  placeholder="Kullanım tavsiyeleri veya teşhis özeti..."
                />
              </div>

              <div className="space-y-3">
                <div className="space-y-1.5">
                  <span className="block text-xs font-semibold text-gray-500">
                    Hızlı Dental İlaç Şablonları (Tıklayınca otomatik AI güvenlik taraması çalışır):
                  </span>
                  <div className="flex flex-wrap gap-1.5">
                    {DENTAL_QUICK_DRUGS.map((preset) => (
                      <button
                        key={preset.medication_name}
                        type="button"
                        onClick={() => handleApplyQuickDrug(preset)}
                        className="px-2.5 py-1 rounded-full text-xs font-medium bg-blue-50 hover:bg-blue-100 text-blue-700 border border-blue-200 transition-colors"
                      >
                        + {preset.medication_name} {preset.dosage}
                      </button>
                    ))}
                  </div>
                </div>

                <div className="flex items-center justify-between">
                  <label className="block text-sm font-semibold text-gray-800">İlaç Listesi</label>
                  <div className="flex items-center gap-3">
                    <button
                      type="button"
                      onClick={() => handleRunAiSafetyCheck()}
                      disabled={checkingSafety}
                      className="text-xs px-2.5 py-1 rounded-lg bg-indigo-50 hover:bg-indigo-100 text-indigo-700 border border-indigo-200 font-semibold flex items-center gap-1"
                    >
                      <ShieldCheck className="w-3.5 h-3.5" />
                      {checkingSafety ? 'Denetleniyor...' : 'AI Alerji & Etkileşim Denetle'}
                    </button>
                    <button
                      type="button"
                      onClick={handleAddItemRow}
                      className="text-xs text-blue-600 hover:text-blue-700 font-medium flex items-center gap-1"
                    >
                      <Plus className="w-3.5 h-3.5" /> İlaç Ekle
                    </button>
                  </div>
                </div>

                {safetyReport && (
                  <div
                    className={`p-3.5 rounded-xl border text-xs space-y-2 ${
                      safetyReport.overall_safety_status === 'CRITICAL_CONTRAINDICATION'
                        ? 'bg-rose-50 border-rose-300 text-rose-900'
                        : safetyReport.overall_safety_status === 'CAUTION'
                          ? 'bg-amber-50 border-amber-300 text-amber-900'
                          : 'bg-emerald-50 border-emerald-300 text-emerald-900'
                    }`}
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <span className="font-bold flex items-center gap-1.5">
                        {safetyReport.overall_safety_status === 'SAFE' ? (
                          <ShieldCheck className="w-4 h-4 text-emerald-600" />
                        ) : (
                          <ShieldAlert className="w-4 h-4 text-rose-600" />
                        )}
                        AI Farmakoloji & Kontrendikasyon Kalkanı
                      </span>
                      <span className="text-[11px] opacity-85">
                        Anamnez Alerjisi: <strong>{safetyReport.patient_allergies_summary}</strong>
                      </span>
                    </div>
                    <p>{safetyReport.summary_tr}</p>

                    {safetyReport.alerts.map((al, aIdx) => (
                      <div
                        key={`${al.medication_name}-${aIdx}`}
                        className="p-2.5 rounded-lg bg-white/90 border border-rose-200 space-y-1.5"
                      >
                        <div className="flex items-center justify-between gap-2">
                          <span className="font-bold text-gray-900">
                            ⚠️ {al.medication_name} ({al.severity})
                          </span>
                          <button
                            type="button"
                            onClick={() =>
                              handleReplaceWithSafeAlternative(
                                al.medication_name,
                                al.safe_alternative_tr
                              )
                            }
                            className="px-2 py-1 rounded bg-emerald-600 hover:bg-emerald-700 text-white text-[11px] font-bold"
                          >
                            Alternatifle Değiştir
                          </button>
                        </div>
                        <p className="text-gray-700">{al.reason_tr}</p>
                        <p className="text-emerald-700 font-semibold">
                          Önerilen Güvenli Alternatif: {al.safe_alternative_tr}
                        </p>
                      </div>
                    ))}
                  </div>
                )}

                {items.map((item, idx) => (
                  <div key={idx} className="p-3 bg-gray-50 rounded-xl border border-gray-200 space-y-2">
                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                      <input
                        type="text"
                        placeholder="İlaç Adı (ör. Paracetamol 500mg)"
                        value={item.medication_name}
                        onChange={(e) => handleItemChange(idx, 'medication_name', e.target.value)}
                        required
                        className="px-3 py-1.5 border border-gray-300 rounded-md text-sm"
                      />
                      <input
                        type="text"
                        placeholder="Doz (ör. 500 mg)"
                        value={item.dosage}
                        onChange={(e) => handleItemChange(idx, 'dosage', e.target.value)}
                        required
                        className="px-3 py-1.5 border border-gray-300 rounded-md text-sm"
                      />
                    </div>
                    <div className="grid grid-cols-3 gap-2">
                      <input
                        type="text"
                        placeholder="Sıklık (ör. 2x daily)"
                        value={item.frequency}
                        onChange={(e) => handleItemChange(idx, 'frequency', e.target.value)}
                        className="px-3 py-1.5 border border-gray-300 rounded-md text-sm"
                      />
                      <input
                        type="text"
                        placeholder="Süre (ör. 5 days)"
                        value={item.duration}
                        onChange={(e) => handleItemChange(idx, 'duration', e.target.value)}
                        className="px-3 py-1.5 border border-gray-300 rounded-md text-sm"
                      />
                      <input
                        type="text"
                        placeholder="Talimat (ör. Tok karnına)"
                        value={item.instructions || ''}
                        onChange={(e) => handleItemChange(idx, 'instructions', e.target.value)}
                        className="px-3 py-1.5 border border-gray-300 rounded-md text-sm"
                      />
                    </div>
                    {items.length > 1 && (
                      <button
                        type="button"
                        onClick={() => handleRemoveItemRow(idx)}
                        className="text-xs text-red-500 hover:text-red-700 font-medium"
                      >
                        Satırı Sil
                      </button>
                    )}
                  </div>
                ))}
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
                  className="px-4 py-2 bg-blue-600 text-white rounded-lg text-sm font-medium hover:bg-blue-700 disabled:opacity-50"
                >
                  {saving ? 'Kaydediliyor...' : 'Taslak Kaydet'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};

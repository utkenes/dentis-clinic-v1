import React, { useState, useEffect } from 'react';
import { Wrench, Plus, AlertTriangle } from 'lucide-react';
import { labsApi } from '../../../lib/api/labsApi';
import { LabJobResponse, LabJobStatus, LabJobType, DentalLabResponse } from '../../../types';
import { Badge } from '../../../components/ui/Badge';

interface Props {
  patientId: number;
}

export const DoctorPatientLabJobsTab: React.FC<Props> = ({ patientId }) => {
  const [jobs, setJobs] = useState<LabJobResponse[]>([]);
  const [labs, setLabs] = useState<DentalLabResponse[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Form state
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [editingJob, setEditingJob] = useState<LabJobResponse | null>(null);
  const [labId, setLabId] = useState<number | ''>('');
  const [jobType, setJobType] = useState<LabJobType>(LabJobType.CROWN);
  const [toothNumbers, setToothNumbers] = useState('');
  const [material, setMaterial] = useState('');
  const [shade, setShade] = useState('');
  const [notes, setNotes] = useState('');
  const [expectedReturnDate, setExpectedReturnDate] = useState('');
  const [saving, setSaving] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);

  const fetchData = async () => {
    setLoading(true);
    setError(null);
    try {
      const [jobsData, labsData] = await Promise.all([
        labsApi.getDoctorLabJobs({ patient_id: patientId }),
        labsApi.getDentalLabs(true),
      ]);
      setJobs(jobsData);
      setLabs(labsData);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Laboratuvar işleri yüklenemedi.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, [patientId]);

  const handleOpenNew = () => {
    setEditingJob(null);
    setLabId(labs.length > 0 ? labs[0].id : '');
    setJobType(LabJobType.CROWN);
    setToothNumbers('');
    setMaterial('');
    setShade('');
    setNotes('');
    setExpectedReturnDate('');
    setFormError(null);
    setIsModalOpen(true);
  };

  const handleOpenEditDraft = (j: LabJobResponse) => {
    if (j.status !== LabJobStatus.DRAFT) return;
    setEditingJob(j);
    setLabId(j.lab_id || '');
    setJobType(j.job_type);
    setToothNumbers(j.tooth_numbers || '');
    setMaterial(j.material || '');
    setShade(j.shade || '');
    setNotes(j.notes || '');
    setExpectedReturnDate(j.expected_return_date || '');
    setFormError(null);
    setIsModalOpen(true);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setFormError(null);

    setSaving(true);
    try {
      if (editingJob) {
        await labsApi.updateDoctorDraftLabJob(editingJob.id, {
          lab_id: labId ? Number(labId) : undefined,
          job_type: jobType,
          tooth_numbers: toothNumbers || undefined,
          material: material || undefined,
          shade: shade || undefined,
          notes: notes || undefined,
          expected_return_date: expectedReturnDate || undefined,
        });
      } else {
        await labsApi.createDoctorLabJob({
          patient_id: patientId,
          lab_id: labId ? Number(labId) : undefined,
          job_type: jobType,
          tooth_numbers: toothNumbers || undefined,
          material: material || undefined,
          shade: shade || undefined,
          notes: notes || undefined,
          expected_return_date: expectedReturnDate || undefined,
        });
      }
      setIsModalOpen(false);
      fetchData();
    } catch (err: any) {
      setFormError(err.response?.data?.detail || 'Laboratuvar işi kaydedilemedi.');
    } finally {
      setSaving(false);
    }
  };

  const handleStatusTransition = async (jobId: number, nextStatus: LabJobStatus) => {
    try {
      await labsApi.updateDoctorLabJobStatus(jobId, { status: nextStatus });
      fetchData();
    } catch (err: any) {
      alert(err.response?.data?.detail || 'Durum güncellenemedi.');
    }
  };

  const getStatusBadge = (j: LabJobResponse) => {
    if (j.is_overdue) {
      return <Badge variant="danger">Gecikmiş (Laboratuvarda)</Badge>;
    }
    switch (j.status) {
      case LabJobStatus.DRAFT:
        return <Badge variant="warning">Taslak</Badge>;
      case LabJobStatus.READY_TO_SEND:
        return <Badge variant="default">Gönderime Hazır</Badge>;
      case LabJobStatus.SENT_TO_LAB:
        return <Badge variant="info">Lab'da</Badge>;
      case LabJobStatus.IN_PROGRESS:
        return <Badge variant="info">Hazırlanıyor</Badge>;
      case LabJobStatus.RETURNED_TO_CLINIC:
        return <Badge variant="success">Klinikte</Badge>;
      case LabJobStatus.QUALITY_CHECK:
        return <Badge variant="warning">Kalite Kontrolde</Badge>;
      case LabJobStatus.REWORK_REQUIRED:
        return <Badge variant="danger">Revizyon İstendi</Badge>;
      case LabJobStatus.READY_FOR_PATIENT:
        return <Badge variant="success">Hastaya Hazır</Badge>;
      case LabJobStatus.DELIVERED:
        return <Badge variant="default">Teslim Edildi</Badge>;
      case LabJobStatus.CANCELLED:
        return <Badge variant="default">İptal</Badge>;
      default:
        return <Badge variant="default">{j.status}</Badge>;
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
          <AlertTriangle className="w-5 h-5 text-red-500" />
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
            <Wrench className="w-5 h-5 text-purple-600" />
            Laboratuvar İşleri (Protez/Kron)
          </h3>
          <p className="text-sm text-gray-500">Hasta protez, zirkonyum ve aligner işlerinin takibi.</p>
        </div>
        <button
          onClick={handleOpenNew}
          className="inline-flex items-center justify-center gap-2 px-4 py-2 bg-purple-600 hover:bg-purple-700 text-white font-medium rounded-lg text-sm transition-colors"
        >
          <Plus className="w-4 h-4" />
          Lab İş Siparişi Ver
        </button>
      </div>

      {jobs.length === 0 ? (
        <div className="text-center py-12 bg-gray-50 rounded-xl border border-dashed border-gray-300">
          <Wrench className="w-12 h-12 text-gray-400 mx-auto mb-3" />
          <h4 className="text-base font-medium text-gray-900">Laboratuvar işi bulunamadı</h4>
          <p className="text-sm text-gray-500 mt-1">Bu hasta için henüz lab siparişi girilmemiş.</p>
        </div>
      ) : (
        <div className="space-y-4">
          {jobs.map((j) => (
            <div key={j.id} className="bg-white border border-gray-200 rounded-xl p-5 shadow-sm space-y-4">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 border-b border-gray-100 pb-3">
                <div className="flex items-center gap-3">
                  <span className="font-mono text-xs font-semibold px-2.5 py-1 bg-purple-50 text-purple-700 rounded-md">
                    #LAB-{j.id}
                  </span>
                  {getStatusBadge(j)}
                  <span className="text-xs text-gray-600 font-medium">
                    {j.job_type} {j.tooth_numbers ? `(Diş: ${j.tooth_numbers})` : ''}
                  </span>
                </div>
                <div className="text-xs text-gray-500">
                  Beklenen Teslim: <strong>{j.expected_return_date || 'Belirtilmedi'}</strong>
                </div>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 text-sm bg-gray-50 p-4 rounded-lg">
                <div>
                  <span className="text-gray-400 text-xs block">Laboratuvar</span>
                  <span className="font-medium text-gray-800">{j.lab?.name || 'Atanmadı'}</span>
                </div>
                <div>
                  <span className="text-gray-400 text-xs block">Materyal & Renk</span>
                  <span className="font-medium text-gray-800">{j.material || '-'} / {j.shade || '-'}</span>
                </div>
                <div>
                  <span className="text-gray-400 text-xs block">Hasta Görünüm Durumu</span>
                  <span className="font-medium text-emerald-700">{j.patient_status_text}</span>
                </div>
              </div>

              {j.notes && (
                <div className="text-xs bg-purple-50/50 p-3 rounded-lg text-purple-900 border border-purple-100">
                  <strong>Notlar:</strong> {j.notes}
                </div>
              )}

              {/* State Transitions */}
              <div className="flex flex-wrap items-center gap-2 pt-2 border-t border-gray-100">
                {j.status === LabJobStatus.DRAFT && (
                  <>
                    <button
                      onClick={() => handleOpenEditDraft(j)}
                      className="px-3 py-1 text-xs bg-gray-100 hover:bg-gray-200 rounded font-medium text-gray-700"
                    >
                      Düzenle
                    </button>
                    <button
                      onClick={() => handleStatusTransition(j.id, LabJobStatus.READY_TO_SEND)}
                      className="px-3 py-1 text-xs bg-purple-600 hover:bg-purple-700 text-white rounded font-medium"
                    >
                      Gönderime Hazırla
                    </button>
                  </>
                )}
                {j.status === LabJobStatus.READY_TO_SEND && (
                  <button
                    onClick={() => handleStatusTransition(j.id, LabJobStatus.SENT_TO_LAB)}
                    className="px-3 py-1 text-xs bg-blue-600 hover:bg-blue-700 text-white rounded font-medium"
                  >
                    Lab'a Gönderildi İşaretle
                  </button>
                )}
                {j.status === LabJobStatus.SENT_TO_LAB && (
                  <button
                    onClick={() => handleStatusTransition(j.id, LabJobStatus.RETURNED_TO_CLINIC)}
                    className="px-3 py-1 text-xs bg-emerald-600 hover:bg-emerald-700 text-white rounded font-medium"
                  >
                    Kliniğe Geldi
                  </button>
                )}
                {j.status === LabJobStatus.RETURNED_TO_CLINIC && (
                  <button
                    onClick={() => handleStatusTransition(j.id, LabJobStatus.QUALITY_CHECK)}
                    className="px-3 py-1 text-xs bg-amber-600 hover:bg-amber-700 text-white rounded font-medium"
                  >
                    Kalite Kontrole Al
                  </button>
                )}
                {j.status === LabJobStatus.QUALITY_CHECK && (
                  <>
                    <button
                      onClick={() => handleStatusTransition(j.id, LabJobStatus.READY_FOR_PATIENT)}
                      className="px-3 py-1 text-xs bg-emerald-600 hover:bg-emerald-700 text-white rounded font-medium"
                    >
                      Kalite Onaylı (Hastaya Hazır)
                    </button>
                    <button
                      onClick={() => handleStatusTransition(j.id, LabJobStatus.REWORK_REQUIRED)}
                      className="px-3 py-1 text-xs bg-red-600 hover:bg-red-700 text-white rounded font-medium"
                    >
                      Revizyon İstet (Rework)
                    </button>
                  </>
                )}
                {j.status === LabJobStatus.REWORK_REQUIRED && (
                  <button
                    onClick={() => handleStatusTransition(j.id, LabJobStatus.SENT_TO_LAB)}
                    className="px-3 py-1 text-xs bg-blue-600 hover:bg-blue-700 text-white rounded font-medium"
                  >
                    Revizyon İle Lab'a Tekrar Gönder
                  </button>
                )}
                {j.status === LabJobStatus.READY_FOR_PATIENT && (
                  <button
                    onClick={() => handleStatusTransition(j.id, LabJobStatus.DELIVERED)}
                    className="px-3 py-1 text-xs bg-gray-800 hover:bg-gray-900 text-white rounded font-medium"
                  >
                    Hastaya Uygulandı / Teslim Edildi
                  </button>
                )}
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Lab Job Form Modal */}
      {isModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">
          <div className="bg-white rounded-2xl max-w-xl w-full p-6 space-y-5">
            <h3 className="text-lg font-bold text-gray-900">
              {editingJob ? 'Lab İş Siparişini Düzenle' : 'Yeni Laboratuvar İş Siparişi'}
            </h3>

            {formError && (
              <div className="p-3 bg-red-50 text-red-700 text-sm rounded-lg flex items-center gap-2">
                <AlertTriangle className="w-4 h-4 text-red-500" />
                <span>{formError}</span>
              </div>
            )}

            <form onSubmit={handleSubmit} className="space-y-4">
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Laboratuvar</label>
                  <select
                    value={labId}
                    onChange={(e) => setLabId(e.target.value ? Number(e.target.value) : '')}
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm bg-white"
                  >
                    <option value="">-- Lab Seçin --</option>
                    {labs.map((l) => (
                      <option key={l.id} value={l.id}>
                        {l.name}
                      </option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">İş Türü</label>
                  <select
                    value={jobType}
                    onChange={(e) => setJobType(e.target.value as LabJobType)}
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm bg-white"
                  >
                    {Object.values(LabJobType).map((t) => (
                      <option key={t} value={t}>
                        {t}
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              <div className="grid grid-cols-3 gap-3">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Diş No(ları)</label>
                  <input
                    type="text"
                    value={toothNumbers}
                    onChange={(e) => setToothNumbers(e.target.value)}
                    placeholder="ör. 11, 12, 21"
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Materyal</label>
                  <input
                    type="text"
                    value={material}
                    onChange={(e) => setMaterial(e.target.value)}
                    placeholder="ör. Zirkonyum"
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Renk (Shade)</label>
                  <input
                    type="text"
                    value={shade}
                    onChange={(e) => setShade(e.target.value)}
                    placeholder="ör. A2"
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm"
                  />
                </div>
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Beklenen Teslim Tarihi</label>
                <input
                  type="date"
                  value={expectedReturnDate}
                  onChange={(e) => setExpectedReturnDate(e.target.value)}
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm"
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Laboratuvar Notları</label>
                <textarea
                  value={notes}
                  onChange={(e) => setNotes(e.target.value)}
                  rows={3}
                  placeholder="Estetik detaylar, marjin ve basamak yönlendirmeleri..."
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm"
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
                  className="px-4 py-2 bg-purple-600 text-white rounded-lg text-sm font-medium hover:bg-purple-700 disabled:opacity-50"
                >
                  {saving ? 'Kaydediliyor...' : 'Taslak Sipariş Kaydet'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};

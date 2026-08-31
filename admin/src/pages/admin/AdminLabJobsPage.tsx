import React, { useState, useEffect } from 'react';
import { Wrench, AlertTriangle, Filter } from 'lucide-react';
import { labsApi } from '../../lib/api/labsApi';
import { LabJobResponse, LabJobMetricsResponse, LabJobStatus } from '../../types';
import { Badge } from '../../components/ui/Badge';

export const AdminLabJobsPage: React.FC = () => {
  const [jobs, setJobs] = useState<LabJobResponse[]>([]);
  const [metrics, setMetrics] = useState<LabJobMetricsResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [statusFilter, setStatusFilter] = useState<string>('');
  const [overdueOnly, setOverdueOnly] = useState<boolean>(false);

  const fetchData = async () => {
    setLoading(true);
    setError(null);
    try {
      const [jobsData, metricsData] = await Promise.all([
        labsApi.getAdminLabJobs({
          status_filter: statusFilter ? (statusFilter as LabJobStatus) : undefined,
          overdue_only: overdueOnly ? true : undefined,
        }),
        labsApi.getAdminLabJobMetrics(),
      ]);
      setJobs(jobsData);
      setMetrics(metricsData);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Laboratuvar işleri verileri yüklenemedi.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, [statusFilter, overdueOnly]);

  const handleStatusTransition = async (jobId: number, nextStatus: LabJobStatus) => {
    try {
      await labsApi.updateAdminLabJobStatus(jobId, { status: nextStatus });
      fetchData();
    } catch (err: any) {
      alert(err.response?.data?.detail || 'Durum güncellenemedi.');
    }
  };

  return (
    <div className="p-6 max-w-7xl mx-auto space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 flex items-center gap-2">
            <Wrench className="w-6 h-6 text-purple-600" />
            Laboratuvar İşleri ve Operasyonel Takip
          </h1>
          <p className="text-sm text-gray-500">Tüm protez, zirkonyum ve aligner işlerinin canlı takip paneli.</p>
        </div>
      </div>

      {/* Metrics Cards */}
      {metrics && (
        <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-6 gap-4">
          <div className="bg-white p-4 rounded-xl border border-gray-200 shadow-sm">
            <span className="text-xs text-gray-400 font-medium block">Toplam İş</span>
            <span className="text-xl font-bold text-gray-900">{metrics.total_count}</span>
          </div>
          <div className="bg-white p-4 rounded-xl border border-gray-200 shadow-sm">
            <span className="text-xs text-gray-400 font-medium block">Bekleyen / Gönderimde</span>
            <span className="text-xl font-bold text-blue-600">{metrics.pending_count}</span>
          </div>
          <div className="bg-white p-4 rounded-xl border border-gray-200 shadow-sm">
            <span className="text-xs text-gray-400 font-medium block">Lab'da Yapımda</span>
            <span className="text-xl font-bold text-purple-600">{metrics.in_progress_count}</span>
          </div>
          <div className="bg-white p-4 rounded-xl border border-gray-200 shadow-sm">
            <span className="text-xs text-gray-400 font-medium block">Bugün Beklenen</span>
            <span className="text-xl font-bold text-amber-600">{metrics.due_today_count}</span>
          </div>
          <div className="bg-white p-4 rounded-xl border border-gray-200 shadow-sm border-l-4 border-l-red-500">
            <span className="text-xs text-red-500 font-medium block">Geciken İşler</span>
            <span className="text-xl font-bold text-red-600">{metrics.overdue_count}</span>
          </div>
          <div className="bg-white p-4 rounded-xl border border-gray-200 shadow-sm border-l-4 border-l-emerald-500">
            <span className="text-xs text-emerald-600 font-medium block">Hastaya Hazır</span>
            <span className="text-xl font-bold text-emerald-700">{metrics.ready_for_patient_count}</span>
          </div>
        </div>
      )}

      {/* Filters Bar */}
      <div className="bg-white p-4 rounded-xl border border-gray-200 shadow-sm flex flex-col sm:flex-row items-center justify-between gap-4">
        <div className="flex flex-wrap items-center gap-3 w-full sm:w-auto">
          <Filter className="w-4 h-4 text-gray-400" />
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="px-3 py-1.5 border border-gray-300 rounded-lg text-sm bg-white"
          >
            <option value="">-- Tüm Statüler --</option>
            {Object.values(LabJobStatus).map((s) => (
              <option key={s} value={s}>
                {s}
              </option>
            ))}
          </select>
          <label className="flex items-center gap-2 text-sm text-gray-700 font-medium cursor-pointer">
            <input
              type="checkbox"
              checked={overdueOnly}
              onChange={(e) => setOverdueOnly(e.target.checked)}
              className="rounded border-gray-300 text-red-600 focus:ring-red-500"
            />
            Sadece Gecikenleri Göster
          </label>
        </div>
      </div>

      {loading ? (
        <div className="flex items-center justify-center p-12">
          <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-purple-600" />
        </div>
      ) : error ? (
        <div className="p-4 bg-red-50 text-red-700 rounded-lg flex items-center justify-between">
          <div className="flex items-center gap-2">
            <AlertTriangle className="w-5 h-5 text-red-500" />
            <span>{error}</span>
          </div>
          <button onClick={fetchData} className="px-3 py-1 bg-red-100 hover:bg-red-200 rounded text-sm font-medium">
            Tekrar Dene
          </button>
        </div>
      ) : jobs.length === 0 ? (
        <div className="text-center py-12 bg-gray-50 rounded-xl border border-dashed border-gray-300">
          <Wrench className="w-12 h-12 text-gray-400 mx-auto mb-3" />
          <h4 className="text-base font-medium text-gray-900">Kayıtlı laboratuvar işi bulunamadı</h4>
        </div>
      ) : (
        <div className="space-y-4">
          {jobs.map((j) => (
            <div key={j.id} className="bg-white border border-gray-200 rounded-xl p-5 shadow-sm space-y-3">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 border-b border-gray-100 pb-3">
                <div className="flex items-center gap-3">
                  <span className="font-mono text-xs font-semibold px-2.5 py-1 bg-purple-50 text-purple-700 rounded-md">
                    #JOB-{j.id}
                  </span>
                  <span className="font-bold text-gray-900 text-sm">
                    {j.patient ? `${j.patient.first_name} ${j.patient.last_name}` : `Hasta #${j.patient_id}`}
                  </span>
                  {j.is_overdue ? (
                    <Badge variant="danger">Gecikmiş</Badge>
                  ) : (
                    <Badge variant="default">{j.status}</Badge>
                  )}
                </div>
                <div className="text-xs text-gray-500">
                  Beklenen Teslim: <strong>{j.expected_return_date || 'Belirtilmedi'}</strong>
                </div>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-4 gap-4 text-xs bg-gray-50 p-3 rounded-lg">
                <div>
                  <span className="text-gray-400 block">Doktor</span>
                  <span className="font-medium text-gray-800">
                    {j.doctor ? `${j.doctor.first_name} ${j.doctor.last_name}` : `-`}
                  </span>
                </div>
                <div>
                  <span className="text-gray-400 block">Laboratuvar</span>
                  <span className="font-medium text-gray-800">{j.lab?.name || '-'}</span>
                </div>
                <div>
                  <span className="text-gray-400 block">İş & Diş No</span>
                  <span className="font-medium text-gray-800">{j.job_type} ({j.tooth_numbers || 'Tüm'})</span>
                </div>
                <div>
                  <span className="text-gray-400 block">Materyal & Renk</span>
                  <span className="font-medium text-gray-800">{j.material || '-'} / {j.shade || '-'}</span>
                </div>
              </div>

              {/* Status Action Buttons */}
              <div className="flex flex-wrap items-center gap-2 pt-2">
                {j.status === LabJobStatus.READY_TO_SEND && (
                  <button
                    onClick={() => handleStatusTransition(j.id, LabJobStatus.SENT_TO_LAB)}
                    className="px-3 py-1 text-xs bg-blue-600 hover:bg-blue-700 text-white rounded font-medium"
                  >
                    Lab'a Gönderildi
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
                    Kalite Kontrolü Başlat
                  </button>
                )}
                {j.status === LabJobStatus.QUALITY_CHECK && (
                  <>
                    <button
                      onClick={() => handleStatusTransition(j.id, LabJobStatus.READY_FOR_PATIENT)}
                      className="px-3 py-1 text-xs bg-emerald-600 hover:bg-emerald-700 text-white rounded font-medium"
                    >
                      Onayla (Hastaya Hazır)
                    </button>
                    <button
                      onClick={() => handleStatusTransition(j.id, LabJobStatus.REWORK_REQUIRED)}
                      className="px-3 py-1 text-xs bg-red-600 hover:bg-red-700 text-white rounded font-medium"
                    >
                      Revizyon İstet
                    </button>
                  </>
                )}
                {j.status === LabJobStatus.READY_FOR_PATIENT && (
                  <button
                    onClick={() => handleStatusTransition(j.id, LabJobStatus.DELIVERED)}
                    className="px-3 py-1 text-xs bg-gray-800 hover:bg-gray-900 text-white rounded font-medium"
                  >
                    Teslim Edildi
                  </button>
                )}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};

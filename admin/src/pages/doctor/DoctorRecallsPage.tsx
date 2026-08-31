import React, { useState, useEffect } from 'react';
import { CalendarClock, AlertCircle, Filter, Clock } from 'lucide-react';
import { recallsApi } from '../../lib/api/recallsApi';
import { RecallResponse, RecallStatus } from '../../types';
import { Badge } from '../../components/ui/Badge';

export const DoctorRecallsPage: React.FC = () => {
  const [recalls, setRecalls] = useState<RecallResponse[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [statusFilter, setStatusFilter] = useState<string>('');
  const [overdueOnly, setOverdueOnly] = useState<boolean>(false);
  const [next7Days, setNext7Days] = useState<boolean>(false);

  const fetchRecalls = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await recallsApi.getDoctorRecalls({
        status_filter: statusFilter ? (statusFilter as RecallStatus) : undefined,
        overdue_only: overdueOnly ? true : undefined,
        next_7_days: next7Days ? true : undefined,
      });
      setRecalls(data);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Kontrol ve takip aramaları yüklenemedi.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchRecalls();
  }, [statusFilter, overdueOnly, next7Days]);

  return (
    <div className="p-6 max-w-7xl mx-auto space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900 flex items-center gap-2">
          <CalendarClock className="w-6 h-6 text-amber-600" />
          Hasta Kontrol ve Takip Listem (Recalls)
        </h1>
        <p className="text-sm text-gray-500">Hastalarınız için oluşturduğunuz takip aramaları ve rutin kontroller.</p>
      </div>

      {/* Filter Bar */}
      <div className="bg-white p-4 rounded-xl border border-gray-200 shadow-sm flex flex-col sm:flex-row items-center justify-between gap-4">
        <div className="flex flex-wrap items-center gap-4 w-full sm:w-auto">
          <Filter className="w-4 h-4 text-gray-400" />
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="px-3 py-1.5 border border-gray-300 rounded-lg text-sm bg-white"
          >
            <option value="">-- Tüm Statüler --</option>
            {Object.values(RecallStatus).map((s) => (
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
            Sadece Gecikenler
          </label>
          <label className="flex items-center gap-2 text-sm text-gray-700 font-medium cursor-pointer">
            <input
              type="checkbox"
              checked={next7Days}
              onChange={(e) => setNext7Days(e.target.checked)}
              className="rounded border-gray-300 text-amber-600 focus:ring-amber-500"
            />
            Gelecek 7 Gün
          </label>
        </div>
      </div>

      {loading ? (
        <div className="flex items-center justify-center p-12">
          <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-amber-600" />
        </div>
      ) : error ? (
        <div className="p-4 bg-red-50 text-red-700 rounded-lg flex items-center justify-between">
          <div className="flex items-center gap-2">
            <AlertCircle className="w-5 h-5 text-red-500" />
            <span>{error}</span>
          </div>
          <button onClick={fetchRecalls} className="px-3 py-1 bg-red-100 hover:bg-red-200 rounded text-sm font-medium">
            Tekrar Dene
          </button>
        </div>
      ) : recalls.length === 0 ? (
        <div className="text-center py-12 bg-gray-50 rounded-xl border border-dashed border-gray-300">
          <CalendarClock className="w-12 h-12 text-gray-400 mx-auto mb-3" />
          <h4 className="text-base font-medium text-gray-900">Takip kaydı bulunamadı</h4>
        </div>
      ) : (
        <div className="space-y-4">
          {recalls.map((r) => (
            <div key={r.id} className="bg-white border border-gray-200 rounded-xl p-5 shadow-sm space-y-3">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 border-b border-gray-100 pb-3">
                <div className="flex items-center gap-3">
                  <span className="font-mono text-xs font-semibold px-2.5 py-1 bg-amber-50 text-amber-700 rounded-md">
                    #REC-{r.id}
                  </span>
                  <span className="font-bold text-gray-900 text-sm">
                    {r.patient ? `${r.patient.first_name} ${r.patient.last_name}` : `Hasta #${r.patient_id}`}
                  </span>
                  {r.is_overdue ? (
                    <Badge variant="danger">Gecikmiş</Badge>
                  ) : (
                    <Badge variant={r.status === RecallStatus.COMPLETED ? 'success' : 'warning'}>{r.status}</Badge>
                  )}
                </div>
                <div className="text-xs text-gray-500 flex items-center gap-1">
                  <Clock className="w-3.5 h-3.5 text-gray-400" />
                  Hedef Tarih: <strong>{r.due_date}</strong>
                </div>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs bg-gray-50 p-3 rounded-lg">
                <div>
                  <span className="text-gray-400 block">Takip Türü & Öncelik</span>
                  <span className="font-medium text-gray-800">{r.recall_type} ({r.priority})</span>
                </div>
                <div>
                  <span className="text-gray-400 block">Bağlı Randevu</span>
                  <span className="font-medium text-blue-600">
                    {r.appointment_id ? `#APP-${r.appointment_id}` : 'Bağlı Randevu Yok'}
                  </span>
                </div>
              </div>

              {r.notes && <p className="text-xs text-gray-600 italic">Not: {r.notes}</p>}
            </div>
          ))}
        </div>
      )}
    </div>
  );
};

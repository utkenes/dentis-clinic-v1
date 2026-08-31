import React, { useState, useEffect } from 'react';
import { CheckSquare, AlertCircle, Filter } from 'lucide-react';
import { tasksApi } from '../../lib/api/tasksApi';
import { ClinicalTaskResponse, TaskStatus, PriorityLevel } from '../../types';
import { Badge } from '../../components/ui/Badge';

export const DoctorTasksPage: React.FC = () => {
  const [tasks, setTasks] = useState<ClinicalTaskResponse[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [assignedToMe, setAssignedToMe] = useState<boolean>(true);
  const [statusFilter, setStatusFilter] = useState<string>('');
  const [overdueOnly, setOverdueOnly] = useState<boolean>(false);

  const fetchData = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await tasksApi.getDoctorTasks({
        assigned_to_me: assignedToMe ? true : undefined,
        status_filter: statusFilter ? (statusFilter as TaskStatus) : undefined,
        overdue_only: overdueOnly ? true : undefined,
      });
      setTasks(data);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Klinik görevler yüklenemedi.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, [assignedToMe, statusFilter, overdueOnly]);

  const handleStatusChange = async (taskId: number, newStatus: TaskStatus) => {
    try {
      await tasksApi.updateDoctorTaskStatus(taskId, { status: newStatus });
      fetchData();
    } catch (err: any) {
      alert(err.response?.data?.detail || 'Görev durumu güncellenemedi.');
    }
  };

  return (
    <div className="p-6 max-w-7xl mx-auto space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900 flex items-center gap-2">
          <CheckSquare className="w-6 h-6 text-indigo-600" />
          Klinik Görevlerim
        </h1>
        <p className="text-sm text-gray-500">Size atanan klinik görevler ve yapılacak işlemler.</p>
      </div>

      {/* Filter Bar */}
      <div className="bg-white p-4 rounded-xl border border-gray-200 shadow-sm flex flex-col sm:flex-row items-center justify-between gap-4">
        <div className="flex flex-wrap items-center gap-4 w-full sm:w-auto">
          <Filter className="w-4 h-4 text-gray-400" />
          <label className="flex items-center gap-2 text-sm text-gray-700 font-medium cursor-pointer">
            <input
              type="checkbox"
              checked={assignedToMe}
              onChange={(e) => setAssignedToMe(e.target.checked)}
              className="rounded border-gray-300 text-indigo-600 focus:ring-indigo-500"
            />
            Sadece Bana Atananlar
          </label>
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="px-3 py-1.5 border border-gray-300 rounded-lg text-sm bg-white"
          >
            <option value="">-- Tüm Statüler --</option>
            {Object.values(TaskStatus).map((s) => (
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
        </div>
      </div>

      {loading ? (
        <div className="flex items-center justify-center p-12">
          <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-indigo-600" />
        </div>
      ) : error ? (
        <div className="p-4 bg-red-50 text-red-700 rounded-lg flex items-center justify-between">
          <div className="flex items-center gap-2">
            <AlertCircle className="w-5 h-5 text-red-500" />
            <span>{error}</span>
          </div>
          <button onClick={fetchData} className="px-3 py-1 bg-red-100 hover:bg-red-200 rounded text-sm font-medium">
            Tekrar Dene
          </button>
        </div>
      ) : tasks.length === 0 ? (
        <div className="text-center py-12 bg-gray-50 rounded-xl border border-dashed border-gray-300">
          <CheckSquare className="w-12 h-12 text-gray-400 mx-auto mb-3" />
          <h4 className="text-base font-medium text-gray-900">Görev bulunamadı</h4>
        </div>
      ) : (
        <div className="space-y-3">
          {tasks.map((t) => (
            <div key={t.id} className="bg-white border border-gray-200 rounded-xl p-5 shadow-sm space-y-3">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 border-b border-gray-100 pb-2">
                <div className="flex items-center gap-3">
                  <span className="font-bold text-gray-900 text-base">{t.title}</span>
                  <Badge variant={t.priority === PriorityLevel.HIGH || t.priority === PriorityLevel.URGENT ? 'danger' : 'default'}>
                    Öncelik: {t.priority}
                  </Badge>
                  {t.is_overdue ? (
                    <Badge variant="danger">Gecikmiş</Badge>
                  ) : (
                    <Badge variant={t.status === TaskStatus.COMPLETED ? 'success' : 'info'}>{t.status}</Badge>
                  )}
                </div>
                <div className="text-xs text-gray-500">
                  Son Tarih: <strong>{t.due_date || 'Belirtilmedi'}</strong>
                </div>
              </div>

              {t.description && <p className="text-xs text-gray-600">{t.description}</p>}

              <div className="flex flex-wrap items-center justify-between gap-2 pt-2 text-xs text-gray-500">
                <div>
                  {t.patient && <span>Hasta: <strong>{t.patient.first_name} {t.patient.last_name}</strong></span>}
                </div>
                <div className="flex items-center gap-2">
                  <span className="font-medium text-gray-700">Durum:</span>
                  <select
                    value={t.status}
                    onChange={(e) => handleStatusChange(t.id, e.target.value as TaskStatus)}
                    className="px-2.5 py-1 text-xs border border-gray-300 rounded-md bg-white font-medium"
                  >
                    {Object.values(TaskStatus).map((s) => (
                      <option key={s} value={s}>
                        {s}
                      </option>
                    ))}
                  </select>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};

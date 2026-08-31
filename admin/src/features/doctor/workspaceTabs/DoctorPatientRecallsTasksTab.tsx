import React, { useState, useEffect } from 'react';
import { CalendarClock, CheckSquare, Plus, AlertCircle, Clock } from 'lucide-react';
import { recallsApi } from '../../../lib/api/recallsApi';
import { tasksApi } from '../../../lib/api/tasksApi';
import { RecallResponse, ClinicalTaskResponse, RecallStatus, RecallType, TaskStatus, PriorityLevel } from '../../../types';
import { Badge } from '../../../components/ui/Badge';

interface Props {
  patientId: number;
}

export const DoctorPatientRecallsTasksTab: React.FC<Props> = ({ patientId }) => {
  const [recalls, setRecalls] = useState<RecallResponse[]>([]);
  const [tasks, setTasks] = useState<ClinicalTaskResponse[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Form states
  const [isRecallModalOpen, setIsRecallModalOpen] = useState(false);
  const [recallType, setRecallType] = useState<RecallType>(RecallType.ROUTINE_CHECKUP);
  const [dueDate, setDueDate] = useState('');
  const [recallNotes, setRecallNotes] = useState('');
  const [savingRecall, setSavingRecall] = useState(false);

  const [isTaskModalOpen, setIsTaskModalOpen] = useState(false);
  const [taskTitle, setTaskTitle] = useState('');
  const [taskDesc, setTaskDesc] = useState('');
  const [taskPriority, setTaskPriority] = useState<PriorityLevel>(PriorityLevel.NORMAL);
  const [taskDueDate, setTaskDueDate] = useState('');
  const [savingTask, setSavingTask] = useState(false);

  const fetchData = async () => {
    setLoading(true);
    setError(null);
    try {
      const [recs, tsks] = await Promise.all([
        recallsApi.getDoctorRecalls({ patient_id: patientId }),
        tasksApi.getDoctorTasks({ patient_id: patientId }),
      ]);
      setRecalls(recs);
      setTasks(tsks);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Takip ve görev verileri yüklenemedi.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, [patientId]);

  const handleCreateRecall = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!dueDate) return;
    setSavingRecall(true);
    try {
      await recallsApi.createDoctorRecall(patientId, {
        patient_id: patientId,
        recall_type: recallType,
        due_date: dueDate,
        notes: recallNotes || undefined,
      });
      setIsRecallModalOpen(false);
      fetchData();
    } catch (err: any) {
      alert(err.response?.data?.detail || 'Hatırlatma kaydı oluşturulamadı.');
    } finally {
      setSavingRecall(false);
    }
  };

  const handleCreateTask = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!taskTitle.trim()) return;
    setSavingTask(true);
    try {
      await tasksApi.createDoctorTask({
        patient_id: patientId,
        title: taskTitle.trim(),
        description: taskDesc || undefined,
        priority: taskPriority,
        due_date: taskDueDate || undefined,
      });
      setIsTaskModalOpen(false);
      fetchData();
    } catch (err: any) {
      alert(err.response?.data?.detail || 'Klinik görev oluşturulamadı.');
    } finally {
      setSavingTask(false);
    }
  };

  const handleTaskStatusChange = async (taskId: number, status: TaskStatus) => {
    try {
      await tasksApi.updateDoctorTaskStatus(taskId, { status });
      fetchData();
    } catch (err: any) {
      alert(err.response?.data?.detail || 'Görev durumu güncellenemedi.');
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
    <div className="space-y-8">
      {/* 1. Recalls Section */}
      <div className="space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <h3 className="text-lg font-semibold text-gray-900 flex items-center gap-2">
              <CalendarClock className="w-5 h-5 text-amber-600" />
              Kontrol ve Takip Aramaları (Recalls)
            </h3>
            <p className="text-sm text-gray-500">Gelecek rutin kontroller ve operasyon sonrası takipler.</p>
          </div>
          <button
            onClick={() => {
              setDueDate('');
              setRecallNotes('');
              setIsRecallModalOpen(true);
            }}
            className="inline-flex items-center justify-center gap-2 px-3 py-1.5 bg-amber-600 hover:bg-amber-700 text-white font-medium rounded-lg text-sm transition-colors"
          >
            <Plus className="w-4 h-4" />
            Hatırlatma Ekle
          </button>
        </div>

        {recalls.length === 0 ? (
          <div className="p-6 bg-gray-50 rounded-xl text-center text-sm text-gray-500 border border-gray-200">
            Bu hasta için kayıtlı hatırlatma/kontrol bulunmuyor.
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {recalls.map((r) => (
              <div key={r.id} className="bg-white border border-gray-200 rounded-xl p-4 space-y-2 shadow-sm">
                <div className="flex items-center justify-between">
                  <span className="font-semibold text-sm text-gray-900">{r.recall_type}</span>
                  {r.is_overdue ? (
                    <Badge variant="danger">Gecikmiş</Badge>
                  ) : (
                    <Badge variant={r.status === RecallStatus.COMPLETED ? 'success' : 'warning'}>{r.status}</Badge>
                  )}
                </div>
                <div className="text-xs text-gray-600 flex items-center gap-1">
                  <Clock className="w-3.5 h-3.5 text-gray-400" />
                  Hedef Tarih: <strong>{r.due_date}</strong>
                </div>
                {r.notes && <p className="text-xs text-gray-500 italic">{r.notes}</p>}
              </div>
            ))}
          </div>
        )}
      </div>

      {/* 2. Clinical Tasks Section */}
      <div className="space-y-4 pt-4 border-t border-gray-200">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <h3 className="text-lg font-semibold text-gray-900 flex items-center gap-2">
              <CheckSquare className="w-5 h-5 text-indigo-600" />
              Klinik Görevler
            </h3>
            <p className="text-sm text-gray-500">Bu hasta ile ilgili personel ve doktor yapılacak işler listesi.</p>
          </div>
          <button
            onClick={() => {
              setTaskTitle('');
              setTaskDesc('');
              setTaskDueDate('');
              setIsTaskModalOpen(true);
            }}
            className="inline-flex items-center justify-center gap-2 px-3 py-1.5 bg-indigo-600 hover:bg-indigo-700 text-white font-medium rounded-lg text-sm transition-colors"
          >
            <Plus className="w-4 h-4" />
            Görev Ekle
          </button>
        </div>

        {tasks.length === 0 ? (
          <div className="p-6 bg-gray-50 rounded-xl text-center text-sm text-gray-500 border border-gray-200">
            Bu hasta ile ilişkili kayıtlı klinik görev bulunmuyor.
          </div>
        ) : (
          <div className="space-y-3">
            {tasks.map((t) => (
              <div key={t.id} className="bg-white border border-gray-200 rounded-xl p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3 shadow-sm">
                <div className="space-y-1">
                  <div className="flex items-center gap-2">
                    <span className="font-semibold text-sm text-gray-900">{t.title}</span>
                    <Badge variant={t.priority === PriorityLevel.HIGH || t.priority === PriorityLevel.URGENT ? 'danger' : 'default'}>
                      {t.priority}
                    </Badge>
                    {t.is_overdue && <Badge variant="danger">Gecikmiş</Badge>}
                  </div>
                  {t.description && <p className="text-xs text-gray-600">{t.description}</p>}
                </div>
                <div className="flex items-center gap-3">
                  <select
                    value={t.status}
                    onChange={(e) => handleTaskStatusChange(t.id, e.target.value as TaskStatus)}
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
            ))}
          </div>
        )}
      </div>

      {/* Recall Form Modal */}
      {isRecallModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">
          <div className="bg-white rounded-2xl max-w-md w-full p-6 space-y-4">
            <h3 className="text-lg font-bold text-gray-900">Kontrol / Takip Araması Ekle</h3>
            <form onSubmit={handleCreateRecall} className="space-y-3">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Takip Türü</label>
                <select
                  value={recallType}
                  onChange={(e) => setRecallType(e.target.value as RecallType)}
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm bg-white"
                >
                  {Object.values(RecallType).map((t) => (
                    <option key={t} value={t}>
                      {t}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Hedef Tarih</label>
                <input
                  type="date"
                  value={dueDate}
                  onChange={(e) => setDueDate(e.target.value)}
                  required
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm"
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Notlar</label>
                <textarea
                  value={recallNotes}
                  onChange={(e) => setRecallNotes(e.target.value)}
                  rows={2}
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm"
                />
              </div>

              <div className="flex justify-end gap-3 pt-3 border-t border-gray-200">
                <button
                  type="button"
                  onClick={() => setIsRecallModalOpen(false)}
                  className="px-4 py-2 border border-gray-300 text-gray-700 rounded-lg text-sm hover:bg-gray-50"
                >
                  İptal
                </button>
                <button
                  type="submit"
                  disabled={savingRecall}
                  className="px-4 py-2 bg-amber-600 text-white rounded-lg text-sm font-medium hover:bg-amber-700 disabled:opacity-50"
                >
                  {savingRecall ? 'Kaydediliyor...' : 'Hatırlatma Oluştur'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Task Form Modal */}
      {isTaskModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">
          <div className="bg-white rounded-2xl max-w-md w-full p-6 space-y-4">
            <h3 className="text-lg font-bold text-gray-900">Klinik Görev Ekle</h3>
            <form onSubmit={handleCreateTask} className="space-y-3">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Başlık</label>
                <input
                  type="text"
                  value={taskTitle}
                  onChange={(e) => setTaskTitle(e.target.value)}
                  required
                  placeholder="ör. Panoramik röntgen takibi"
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm"
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Açıklama</label>
                <textarea
                  value={taskDesc}
                  onChange={(e) => setTaskDesc(e.target.value)}
                  rows={2}
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm"
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Öncelik</label>
                  <select
                    value={taskPriority}
                    onChange={(e) => setTaskPriority(e.target.value as PriorityLevel)}
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm bg-white"
                  >
                    {Object.values(PriorityLevel).map((p) => (
                      <option key={p} value={p}>
                        {p}
                      </option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Son Tarih</label>
                  <input
                    type="date"
                    value={taskDueDate}
                    onChange={(e) => setTaskDueDate(e.target.value)}
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm"
                  />
                </div>
              </div>

              <div className="flex justify-end gap-3 pt-3 border-t border-gray-200">
                <button
                  type="button"
                  onClick={() => setIsTaskModalOpen(false)}
                  className="px-4 py-2 border border-gray-300 text-gray-700 rounded-lg text-sm hover:bg-gray-50"
                >
                  İptal
                </button>
                <button
                  type="submit"
                  disabled={savingTask}
                  className="px-4 py-2 bg-indigo-600 text-white rounded-lg text-sm font-medium hover:bg-indigo-700 disabled:opacity-50"
                >
                  {savingTask ? 'Kaydediliyor...' : 'Görev Oluştur'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};

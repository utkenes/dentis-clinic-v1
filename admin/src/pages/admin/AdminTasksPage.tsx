import React, { useState, useEffect } from 'react';
import { CheckSquare, Plus, AlertCircle, Filter } from 'lucide-react';
import { tasksApi } from '../../lib/api/tasksApi';
import { adminStaffApi } from '../../lib/api/adminStaffApi';
import { ClinicalTaskResponse, TaskStatus, PriorityLevel, StaffListItem } from '../../types';
import { Badge } from '../../components/ui/Badge';

export const AdminTasksPage: React.FC = () => {
  const [tasks, setTasks] = useState<ClinicalTaskResponse[]>([]);
  const [staffList, setStaffList] = useState<StaffListItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [statusFilter, setStatusFilter] = useState<string>('');
  const [overdueOnly, setOverdueOnly] = useState<boolean>(false);
  const [highPriorityOnly, setHighPriorityOnly] = useState<boolean>(false);

  // Modal
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [title, setTitle] = useState('');
  const [description, setDescription] = useState('');
  const [priority, setPriority] = useState<PriorityLevel>(PriorityLevel.NORMAL);
  const [assignedUserId, setAssignedUserId] = useState<number | ''>('');
  const [dueDate, setDueDate] = useState('');
  const [saving, setSaving] = useState(false);
  const [modalError, setModalError] = useState<string | null>(null);

  const fetchData = async () => {
    setLoading(true);
    setError(null);
    try {
      const [tsks, stff] = await Promise.all([
        tasksApi.getAdminTasks({
          status_filter: statusFilter ? (statusFilter as TaskStatus) : undefined,
          overdue_only: overdueOnly ? true : undefined,
          high_priority_only: highPriorityOnly ? true : undefined,
        }),
        adminStaffApi.getStaffList(),
      ]);
      setTasks(tsks);
      setStaffList(stff);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Klinik görevler yüklenemedi.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, [statusFilter, overdueOnly, highPriorityOnly]);

  const handleOpenNew = () => {
    setTitle('');
    setDescription('');
    setPriority(PriorityLevel.NORMAL);
    setAssignedUserId(staffList.length > 0 ? staffList[0].id : '');
    setDueDate('');
    setModalError(null);
    setIsModalOpen(true);
  };

  const handleStatusChange = async (taskId: number, newStatus: TaskStatus) => {
    try {
      await tasksApi.updateAdminTaskStatus(taskId, { status: newStatus });
      fetchData();
    } catch (err: any) {
      alert(err.response?.data?.detail || 'Görev durumu güncellenemedi.');
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!title.trim()) return;
    setSaving(true);
    setModalError(null);

    try {
      await tasksApi.createAdminTask({
        title: title.trim(),
        description: description || undefined,
        priority,
        assigned_user_id: assignedUserId ? Number(assignedUserId) : undefined,
        due_date: dueDate || undefined,
      });
      setIsModalOpen(false);
      fetchData();
    } catch (err: any) {
      setModalError(err.response?.data?.detail || 'Görev oluşturulamadı.');
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="p-6 max-w-7xl mx-auto space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 flex items-center gap-2">
            <CheckSquare className="w-6 h-6 text-indigo-600" />
            Klinik Görev Yönetimi
          </h1>
          <p className="text-sm text-gray-500">Personel ve doktor iş listesi, görev atama ve durum takibi.</p>
        </div>
        <button
          onClick={handleOpenNew}
          className="inline-flex items-center justify-center gap-2 px-4 py-2 bg-indigo-600 hover:bg-indigo-700 text-white font-medium rounded-lg text-sm transition-colors shadow-sm"
        >
          <Plus className="w-4 h-4" />
          Yeni Görev Ekle
        </button>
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
          <label className="flex items-center gap-2 text-sm text-gray-700 font-medium cursor-pointer">
            <input
              type="checkbox"
              checked={highPriorityOnly}
              onChange={(e) => setHighPriorityOnly(e.target.checked)}
              className="rounded border-gray-300 text-indigo-600 focus:ring-indigo-500"
            />
            Yüksek Öncelikliler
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
                <div className="flex items-center gap-4">
                  <span>Atanan Kullanıcı: <strong>{t.assigned_user ? t.assigned_user.email : 'Atanmadı'}</strong></span>
                  {t.patient && <span>Hasta: {t.patient.first_name} {t.patient.last_name}</span>}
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

      {/* Task Form Modal */}
      {isModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">
          <div className="bg-white rounded-2xl max-w-md w-full p-6 space-y-4">
            <h3 className="text-lg font-bold text-gray-900">Yeni Klinik Görev Oluştur</h3>

            {modalError && (
              <div className="p-3 bg-red-50 text-red-700 text-sm rounded-lg flex items-center gap-2">
                <AlertCircle className="w-4 h-4 text-red-500" />
                <span>{modalError}</span>
              </div>
            )}

            <form onSubmit={handleSubmit} className="space-y-3">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Görev Başlığı *</label>
                <input
                  type="text"
                  value={title}
                  onChange={(e) => setTitle(e.target.value)}
                  required
                  placeholder="ör. Panoramik röntgen kontrolü"
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm"
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Açıklama</label>
                <textarea
                  value={description}
                  onChange={(e) => setDescription(e.target.value)}
                  rows={2}
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm"
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Atanacak Personel</label>
                <select
                  value={assignedUserId}
                  onChange={(e) => setAssignedUserId(e.target.value ? Number(e.target.value) : '')}
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm bg-white"
                >
                  <option value="">-- Atama Yapma --</option>
                  {staffList.map((s) => (
                    <option key={s.id} value={s.id}>
                      {s.email} ({s.role})
                    </option>
                  ))}
                </select>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Öncelik</label>
                  <select
                    value={priority}
                    onChange={(e) => setPriority(e.target.value as PriorityLevel)}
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
                    value={dueDate}
                    onChange={(e) => setDueDate(e.target.value)}
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm"
                  />
                </div>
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
                  className="px-4 py-2 bg-indigo-600 text-white rounded-lg text-sm font-medium hover:bg-indigo-700 disabled:opacity-50"
                >
                  {saving ? 'Kaydediliyor...' : 'Görev Oluştur'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};

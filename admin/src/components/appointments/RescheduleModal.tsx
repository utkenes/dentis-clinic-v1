import React, { useState } from 'react';
import { X, Calendar, AlertTriangle, ShieldAlert } from 'lucide-react';
import api from '../../lib/api/axios';


interface RescheduleModalProps {
  isOpen: boolean;
  onClose: () => void;
  appointmentId: number;
  currentStartDate: string;
  onSuccess: () => void;
}

export const RescheduleModal: React.FC<RescheduleModalProps> = ({
  isOpen,
  onClose,
  appointmentId,
  currentStartDate,
  onSuccess,
}) => {
  const [newDate, setNewDate] = useState('');
  const [newTime, setNewTime] = useState('09:00');
  const [rescheduleReason, setRescheduleReason] = useState('');
  const [isAdminOverride, setIsAdminOverride] = useState(false);
  const [overrideReason, setOverrideReason] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  if (!isOpen) return null;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newDate || !rescheduleReason.trim()) {
      setError('Lütfen yeni tarih ve yeniden planlama gerekçesini giriniz.');
      return;
    }
    if (isAdminOverride && !overrideReason.trim()) {
      setError('Admin override seçildiğinde override gerekçesi zorunludur.');
      return;
    }

    setLoading(true);
    setError(null);

    try {
      const newStartDatetime = `${newDate}T${newTime}:00Z`;
      await api.post(`/admin/appointments/${appointmentId}/reschedule`, {
        new_start_datetime: newStartDatetime,
        reschedule_reason: rescheduleReason.trim(),
        is_admin_override: isAdminOverride,
        override_reason: isAdminOverride ? overrideReason.trim() : null,
      });

      onSuccess();
      onClose();
    } catch (err: any) {
      const msg = err.response?.data?.message || err.response?.data?.detail || 'Yeniden planlama başarısız oldu.';
      setError(msg);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/60 backdrop-blur-sm p-4">
      <div className="bg-white rounded-2xl shadow-xl max-w-lg w-full overflow-hidden border border-slate-100 animate-in fade-in zoom-in duration-200">
        <div className="flex justify-between items-center px-6 py-4 border-b border-slate-100 bg-slate-50/50">
          <div className="flex items-center gap-2 text-slate-800 font-semibold">
            <Calendar className="w-5 h-5 text-sky-600" />
            <span>Randevuyu Yeniden Planla (#{appointmentId})</span>
          </div>
          <button
            onClick={onClose}
            className="text-slate-400 hover:text-slate-600 rounded-lg p-1 transition-colors"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="p-6 space-y-4">
          {error && (
            <div className="p-3.5 rounded-xl bg-red-50 border border-red-200 text-red-700 text-sm flex items-start gap-2">
              <AlertTriangle className="w-5 h-5 text-red-600 shrink-0 mt-0.5" />
              <span>{error}</span>
            </div>
          )}

          <div>
            <label className="block text-xs font-semibold text-slate-500 uppercase tracking-wider mb-1">
              Mevcut Tarih & Saat
            </label>
            <div className="text-sm font-medium text-slate-700 bg-slate-100 p-2.5 rounded-xl">
              {new Date(currentStartDate).toLocaleString('tr-TR')}
            </div>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold text-slate-500 uppercase tracking-wider mb-1">
                Yeni Tarih
              </label>
              <input
                type="date"
                value={newDate}
                onChange={(e) => setNewDate(e.target.value)}
                className="w-full px-3 py-2 rounded-xl border border-slate-200 focus:outline-none focus:ring-2 focus:ring-sky-500/20 focus:border-sky-500 text-sm"
                required
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-500 uppercase tracking-wider mb-1">
                Yeni Saat
              </label>
              <input
                type="time"
                value={newTime}
                onChange={(e) => setNewTime(e.target.value)}
                className="w-full px-3 py-2 rounded-xl border border-slate-200 focus:outline-none focus:ring-2 focus:ring-sky-500/20 focus:border-sky-500 text-sm"
                required
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-500 uppercase tracking-wider mb-1">
              Yeniden Planlama Gerekçesi *
            </label>
            <textarea
              value={rescheduleReason}
              onChange={(e) => setRescheduleReason(e.target.value)}
              placeholder="Örn: Hastanın iş programı çakıştı, doktora talep iletildi..."
              rows={2}
              className="w-full px-3 py-2 rounded-xl border border-slate-200 focus:outline-none focus:ring-2 focus:ring-sky-500/20 focus:border-sky-500 text-sm"
              required
            />
          </div>

          <div className="p-3.5 bg-amber-50/60 rounded-xl border border-amber-200/60 space-y-2">
            <label className="flex items-center gap-2 cursor-pointer">
              <input
                type="checkbox"
                checked={isAdminOverride}
                onChange={(e) => setIsAdminOverride(e.target.checked)}
                className="w-4 h-4 rounded text-sky-600 focus:ring-sky-500"
              />
              <span className="text-xs font-semibold text-amber-900 flex items-center gap-1">
                <ShieldAlert className="w-3.5 h-3.5 text-amber-600" />
                Admin Override Kullan (Çakışma / Çalışma saati engelini baypas et)
              </span>
            </label>

            {isAdminOverride && (
              <input
                type="text"
                value={overrideReason}
                onChange={(e) => setOverrideReason(e.target.value)}
                placeholder="Admin override gerekçesini belirtiniz (Zorunlu)..."
                className="w-full px-3 py-1.5 rounded-lg border border-amber-300 bg-white text-xs focus:outline-none focus:ring-2 focus:ring-amber-500/20"
                required={isAdminOverride}
              />
            )}
          </div>

          <div className="flex justify-end gap-2 pt-2">
            <button
              type="button"
              onClick={onClose}
              className="px-4 py-2 text-sm font-medium text-slate-600 hover:bg-slate-100 rounded-xl transition-colors"
            >
              İptal
            </button>
            <button
              type="submit"
              disabled={loading}
              className="px-4 py-2 text-sm font-medium text-white bg-sky-600 hover:bg-sky-700 rounded-xl shadow-sm transition-colors disabled:opacity-50"
            >
              {loading ? 'Kaydediliyor...' : 'Randevuyu Güncelle'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};

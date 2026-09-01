import React, { useState } from 'react';
import { X, AlertOctagon } from 'lucide-react';
import { CancellationReason } from '../../types';
import api from '../../lib/api/axios';


interface CancellationModalProps {
  isOpen: boolean;
  onClose: () => void;
  appointmentId: number;
  onSuccess: () => void;
}

export const CancellationModal: React.FC<CancellationModalProps> = ({
  isOpen,
  onClose,
  appointmentId,
  onSuccess,
}) => {
  const [reason, setReason] = useState<CancellationReason>(CancellationReason.PATIENT_REQUEST);
  const [note, setNote] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  if (!isOpen) return null;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);

    try {
      await api.post(`/admin/appointments/${appointmentId}/cancel`, {
        cancellation_reason: reason,
        cancellation_note: note.trim() || null,
      });

      onSuccess();
      onClose();
    } catch (err: any) {
      const msg = err.response?.data?.message || err.response?.data?.detail || 'İptal işlemi başarısız oldu.';
      setError(msg);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/60 backdrop-blur-sm p-4">
      <div className="bg-white rounded-2xl shadow-xl max-w-md w-full overflow-hidden border border-slate-100 animate-in fade-in zoom-in duration-200">
        <div className="flex justify-between items-center px-6 py-4 border-b border-slate-100 bg-red-50/30">
          <div className="flex items-center gap-2 text-red-700 font-semibold">
            <AlertOctagon className="w-5 h-5 text-red-600" />
            <span>Randevuyu İptal Et (#{appointmentId})</span>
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
            <div className="p-3.5 rounded-xl bg-red-50 border border-red-200 text-red-700 text-sm">
              {error}
            </div>
          )}

          <div>
            <label className="block text-xs font-semibold text-slate-500 uppercase tracking-wider mb-1">
              İptal Gerekçesi Kategori *
            </label>
            <select
              value={reason}
              onChange={(e) => setReason(e.target.value as CancellationReason)}
              className="w-full px-3 py-2.5 rounded-xl border border-slate-200 focus:outline-none focus:ring-2 focus:ring-red-500/20 focus:border-red-500 text-sm bg-white"
            >
              <option value={CancellationReason.PATIENT_REQUEST}>Hasta Talebi</option>
              <option value={CancellationReason.DOCTOR_UNAVAILABLE}>Doktor Müsait Değil / İzinli</option>
              <option value={CancellationReason.CLINIC_REQUEST}>Klinik Talebi / Program Değişikliği</option>
              <option value={CancellationReason.PAYMENT_ISSUE}>Ödeme / Kapora Sorunu</option>
              <option value={CancellationReason.DUPLICATE}>Mükerrer Randevu</option>
              <option value={CancellationReason.OTHER}>Diğer</option>
            </select>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-500 uppercase tracking-wider mb-1">
              Ek İptal Notu
            </label>
            <textarea
              value={note}
              onChange={(e) => setNote(e.target.value)}
              placeholder="İptal hakkında detaylı bilgi yazabilirsiniz..."
              rows={3}
              className="w-full px-3 py-2 rounded-xl border border-slate-200 focus:outline-none focus:ring-2 focus:ring-red-500/20 focus:border-red-500 text-sm"
            />
          </div>

          <div className="flex justify-end gap-2 pt-2">
            <button
              type="button"
              onClick={onClose}
              className="px-4 py-2 text-sm font-medium text-slate-600 hover:bg-slate-100 rounded-xl transition-colors"
            >
              Vazgeç
            </button>
            <button
              type="submit"
              disabled={loading}
              className="px-4 py-2 text-sm font-medium text-white bg-red-600 hover:bg-red-700 rounded-xl shadow-sm transition-colors disabled:opacity-50"
            >
              {loading ? 'İptal Ediliyor...' : 'İptal Et'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};

import React, { useState, useEffect } from 'react';
import { Layers, Check } from 'lucide-react';
import { sterilizationApi } from '../../lib/api/sterilizationApi';
import { InstrumentSet, InstrumentSetUsage } from '../../types/inventory';
import { Badge } from '../../components/ui/Badge';

interface Props {
  isOpen: boolean;
  appointmentId: number;
  patientId: number;
  onClose: () => void;
  onSuccess: () => void;
}

export const DoctorInstrumentSetModal: React.FC<Props> = ({
  isOpen,
  appointmentId,
  patientId,
  onClose,
  onSuccess,
}) => {
  const [sterileSets, setSterileSets] = useState<InstrumentSet[]>([]);
  const [assignedUsages, setAssignedUsages] = useState<InstrumentSetUsage[]>([]);
  const [, setLoading] = useState(true);


  const [selectedSetId, setSelectedSetId] = useState<number | undefined>();
  const [submitting, setSubmitting] = useState(false);

  const fetchSetsAndUsages = async () => {
    try {
      const [setsList, usagesList] = await Promise.all([
        sterilizationApi.getAvailableSterileSets(),
        sterilizationApi.getAppointmentInstrumentSets(appointmentId),
      ]);
      setSterileSets(setsList);
      setAssignedUsages(usagesList);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (isOpen) {
      setLoading(true);
      fetchSetsAndUsages();
    }
  }, [isOpen, appointmentId]);

  if (!isOpen) return null;

  const handleAssignSet = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedSetId) return;

    setSubmitting(true);
    try {
      await sterilizationApi.assignSetToAppointment(appointmentId, {
        instrument_set_id: selectedSetId,
        patient_id: patientId,
      });
      setSelectedSetId(undefined);
      await fetchSetsAndUsages();
      onSuccess();
    } catch (err: any) {
      alert(err.response?.data?.detail || 'Alet seti atanamadı.');
    } finally {
      setSubmitting(false);
    }
  };

  const handleCompleteUsage = async (usageId: number) => {
    try {
      await sterilizationApi.completeSetUsage(appointmentId, usageId);
      await fetchSetsAndUsages();
      onSuccess();
    } catch (err: any) {
      alert(err.response?.data?.detail || 'Set kullanımı tamamlanamadı.');
    }
  };

  return (
    <div className="fixed inset-0 bg-black/50 z-50 flex items-center justify-center p-4">
      <div className="bg-white rounded-2xl max-w-xl w-full p-6 space-y-4 shadow-xl">
        <div className="flex items-center justify-between border-b pb-3">
          <h3 className="font-bold text-base text-gray-900 flex items-center gap-2">
            <Layers className="w-5 h-5 text-purple-600" /> Atanan Steril Alet Seti
          </h3>
          <button onClick={onClose} className="text-gray-400 hover:text-gray-600">✕</button>
        </div>

        {/* Currently Assigned Instrument Sets */}
        <div className="space-y-2">
          <div className="font-bold text-xs text-gray-700">Bu Randevuya Atanmış Setler:</div>
          {assignedUsages.length === 0 ? (
            <div className="text-xs text-gray-400 italic p-2 bg-gray-50 rounded">
              Henüz bu randevuya steril alet seti atanmadı.
            </div>
          ) : (
            <div className="space-y-2">
              {assignedUsages.map((u) => {
                const isCompleted = u.completed_at !== null;
                return (
                  <div
                    key={u.id}
                    className={`p-3 rounded-xl border flex items-center justify-between text-xs ${
                      isCompleted ? 'bg-gray-50 border-gray-200' : 'bg-purple-50 border-purple-200'
                    }`}
                  >
                    <div>
                      <div className="font-bold text-gray-900">
                        {u.instrument_set_name || `Set #${u.instrument_set_id}`}
                      </div>
                      <div className="text-[11px] text-gray-500">
                        Başlangıç: {new Date(u.started_at).toLocaleTimeString('tr-TR')}
                        {isCompleted && ` • Tamamlandı: ${new Date(u.completed_at!).toLocaleTimeString('tr-TR')}`}
                      </div>
                    </div>

                    <div className="flex items-center gap-2">
                      <Badge variant={isCompleted ? 'default' : 'info'}>
                        {isCompleted ? 'Kullanıldı (Kirli)' : 'Aktif Kullanımda'}
                      </Badge>
                      {!isCompleted && (
                        <button
                          type="button"
                          onClick={() => handleCompleteUsage(u.id)}
                          className="px-2.5 py-1 bg-green-600 text-white rounded text-[11px] font-bold hover:bg-green-700"
                        >
                          Bırak (Used)
                        </button>
                      )}
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>

        {/* Assign New Set Form */}
        <form onSubmit={handleAssignSet} className="p-4 bg-gray-50 border rounded-xl space-y-3 text-xs">
          <div className="font-bold text-gray-900 border-b pb-1">Steril Set Atama Yap</div>

          <div>
            <label className="font-semibold text-gray-700 block mb-1">Kullanılabilir Steril Set Seçin *</label>
            <select
              value={selectedSetId || ''}
              onChange={(e) => setSelectedSetId(e.target.value ? Number(e.target.value) : undefined)}
              className="w-full p-2 border rounded-lg bg-white"
              required
            >
              <option value="">-- Steril Hazır Set Seçiniz --</option>
              {sterileSets.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.name} ({s.code}) - [{s.set_type || 'Genel'}]
                </option>
              ))}
            </select>
            {sterileSets.length === 0 && (
              <p className="text-[11px] text-amber-700 mt-1 font-medium">
                Şu anda kullanıma hazır steril alet seti bulunmuyor.
              </p>
            )}
          </div>

          <div className="flex justify-end pt-2">
            <button
              type="submit"
              disabled={submitting || sterileSets.length === 0}
              className="px-4 py-2 bg-purple-700 hover:bg-purple-800 text-white rounded-lg font-bold flex items-center gap-1 disabled:opacity-50"
            >
              <Check className="w-4 h-4" /> Seti Koltuğa Ata
            </button>
          </div>
        </form>

        <div className="flex justify-end pt-2">
          <button
            type="button"
            onClick={onClose}
            className="px-4 py-2 bg-gray-100 hover:bg-gray-200 text-gray-700 rounded-lg text-xs font-semibold"
          >
            Kapat
          </button>
        </div>
      </div>
    </div>
  );
};

import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { AlertTriangle, Bot, CheckCircle2, FolderOpen } from 'lucide-react';
import { aiClinicalApi, AiTriageLogResponse } from '../../lib/api/aiClinicalApi';
import { Badge } from '../../components/ui/Badge';

export const DoctorGlobalTriageQueueCard: React.FC = () => {
  const navigate = useNavigate();
  const [queue, setQueue] = useState<AiTriageLogResponse[]>([]);
  const [reviewingId, setReviewingId] = useState<number | null>(null);

  const loadQueue = async () => {
    try {
      const items = await aiClinicalApi.getClinicTriageQueue(true, 0);
      if (Array.isArray(items)) {
        setQueue(items);
      }
    } catch {
      // Test ortamı veya ağ kesintisinde sessizce boş liste tut
    }
  };

  useEffect(() => {
    loadQueue();
  }, []);

  const handleMarkReviewed = async (logId: number) => {
    setReviewingId(logId);
    try {
      await aiClinicalApi.markTriageLogReviewed(logId);
      setQueue((prev) => prev.filter((item) => item.id !== logId));
    } catch {
      // Hata durumunda mevcut listeyi koru
    } finally {
      setReviewingId(null);
    }
  };

  if (queue.length === 0) {
    return null;
  }

  return (
    <div className="bg-white rounded-2xl border-2 border-rose-200 p-5 shadow-sm space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-rose-100 pb-3">
        <div className="flex items-center gap-2.5">
          <div className="p-2 rounded-xl bg-rose-100 text-rose-700">
            <Bot className="w-5 h-5" />
          </div>
          <div>
            <h2 className="text-base font-bold text-gray-900 flex items-center gap-2">
              <span>AI Acil Hasta Triyaj Gelen Kutusu</span>
              <Badge variant="danger">{queue.length} İncelenmemiş Bildirim</Badge>
            </h2>
            <p className="text-xs text-gray-500">
              Hastaların web veya mobil AI asistan üzerinden ilettiği muayene öncesi/sonrası triyaj uyarıları (aciliyet sırasına göre).
            </p>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
        {queue.slice(0, 6).map((item) => {
          const isEmergency = item.urgency_score >= 75;
          return (
            <div
              key={item.id}
              className={`p-4 rounded-xl border space-y-2.5 ${
                isEmergency
                  ? 'bg-rose-50/70 border-rose-300'
                  : 'bg-amber-50/50 border-amber-200'
              }`}
            >
              <div className="flex items-start justify-between gap-2">
                <div>
                  <span className="text-sm font-bold text-gray-900">
                    {item.patient_full_name || `Hasta #${item.patient_id}`}
                  </span>
                  <p className="text-[11px] text-gray-500">
                    {item.mode === 'PRE_VISIT' ? 'Muayene Öncesi Triyaj' : 'Muayene Sonrası Takip'} •{' '}
                    Branş: <strong>{item.recommended_department}</strong>
                  </p>
                </div>
                <Badge variant={isEmergency ? 'danger' : 'warning'}>
                  {item.triage_badge_tr} ({item.urgency_score}/100)
                </Badge>
              </div>

              <p className="text-xs text-gray-800 line-clamp-2 italic">
                {`"${item.patient_message}"`}
              </p>

              {item.red_flag_alerts.length > 0 && (
                <div className="flex items-start gap-1.5 text-[11px] text-rose-800 font-semibold">
                  <AlertTriangle className="w-3.5 h-3.5 text-rose-600 shrink-0 mt-0.5" />
                  <span className="line-clamp-1">{item.red_flag_alerts[0]}</span>
                </div>
              )}

              <div className="pt-2 border-t border-gray-200/70 flex items-center justify-between gap-2">
                <button
                  type="button"
                  onClick={() => navigate(`/doctor/workspace?patient_id=${item.patient_id}`)}
                  className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg bg-white border border-gray-300 hover:bg-gray-50 text-xs font-semibold text-gray-800"
                >
                  <FolderOpen className="w-3.5 h-3.5 text-sky-600" />
                  <span>Hasta Dosyası</span>
                </button>

                <button
                  type="button"
                  onClick={() => handleMarkReviewed(item.id)}
                  disabled={reviewingId === item.id}
                  className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-semibold disabled:opacity-50"
                >
                  <CheckCircle2 className="w-3.5 h-3.5" />
                  <span>{reviewingId === item.id ? '...' : 'İncelendi'}</span>
                </button>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
};

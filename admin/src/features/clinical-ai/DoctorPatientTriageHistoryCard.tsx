import React from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { aiClinicalApi } from '../../lib/api/aiClinicalApi';
import { Badge } from '../../components/ui/Badge';
import { Button } from '../../components/ui/Button';
import { Bot, CheckCircle2, ShieldAlert } from 'lucide-react';

interface DoctorPatientTriageHistoryCardProps {
  patientId: number;
}

export const DoctorPatientTriageHistoryCard: React.FC<DoctorPatientTriageHistoryCardProps> = ({
  patientId,
}) => {
  const queryClient = useQueryClient();

  const { data: logs = [] } = useQuery({
    queryKey: ['patient-ai-triage-logs', patientId],
    queryFn: () => aiClinicalApi.getPatientTriageLogs(patientId),
    enabled: patientId > 0,
  });

  const reviewMutation = useMutation({
    mutationFn: (logId: number) => aiClinicalApi.markTriageLogReviewed(logId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['patient-ai-triage-logs', patientId] });
    },
  });

  if (logs.length === 0) return null;

  return (
    <div className="bg-white rounded-xl border border-sky-200 p-4 space-y-3 shadow-2xs">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <Bot className="w-5 h-5 text-sky-600" />
          <h3 className="text-sm font-bold text-gray-900">
            Hastanın AI Ön-Muayene & Bakım Triyaj Bildirimleri ({logs.length})
          </h3>
        </div>
        <span className="text-[11px] text-gray-500">Hasta Portalı & Mobil Senkronize</span>
      </div>

      <div className="space-y-2.5 max-h-[260px] overflow-y-auto pr-1">
        {logs.map((log) => (
          <div
            key={log.id}
            className={`p-3 rounded-xl border text-xs space-y-2 ${
              log.urgency_score >= 75
                ? 'bg-rose-50/70 border-rose-200'
                : log.urgency_score >= 50
                  ? 'bg-amber-50/70 border-amber-200'
                  : 'bg-slate-50 border-slate-200'
            }`}
          >
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <Badge
                  variant={
                    log.urgency_score >= 75
                      ? 'danger'
                      : log.urgency_score >= 50
                        ? 'warning'
                        : 'info'
                  }
                >
                  {log.triage_badge_tr}
                </Badge>
                <span className="font-mono font-bold text-gray-800">
                  Skor: {log.urgency_score}/100
                </span>
                <span className="text-gray-500">
                  ({log.mode === 'PRE_VISIT' ? 'Muayene Öncesi' : 'Muayene Sonrası'})
                </span>
              </div>

              {log.is_reviewed_by_doctor ? (
                <span className="inline-flex items-center gap-1 text-emerald-700 font-bold">
                  <CheckCircle2 className="w-3.5 h-3.5" /> Hekim İnceledi
                </span>
              ) : (
                <Button
                  size="sm"
                  variant="outline"
                  onClick={() => reviewMutation.mutate(log.id)}
                  disabled={reviewMutation.isPending}
                  className="text-[11px] py-1 px-2"
                >
                  ✓ İncelendi İşaretle
                </Button>
              )}
            </div>

            <p className="text-gray-900 font-medium">
              Hasta Mesajı: &ldquo;{log.patient_message}&rdquo;
              {log.pain_scale !== null && log.pain_scale !== undefined && (
                <span className="ml-2 text-gray-600">(VAS Ağrı: {log.pain_scale}/10)</span>
              )}
            </p>

            {log.probable_conditions.length > 0 && (
              <p className="text-gray-600">
                <strong>Ön Değerlendirme:</strong> {log.probable_conditions.join(' • ')}
              </p>
            )}

            {log.red_flag_alerts.length > 0 && (
              <div className="flex items-start gap-1.5 text-rose-700 font-medium">
                <ShieldAlert className="w-3.5 h-3.5 shrink-0 mt-0.5" />
                <span>{log.red_flag_alerts[0]}</span>
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
};

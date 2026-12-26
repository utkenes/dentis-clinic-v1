import React, { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { clinicalApi } from '../../../lib/api/clinicalApi';
import { ToothFindingCreate } from '../../../types/clinical';
import { OdontogramChart } from '../../patients/OdontogramChart';
import { FindingFormModal } from '../../patients/FindingFormModal';
import { Button } from '../../../components/ui/Button';
import { Spinner } from '../../../components/ui/Spinner';
import { AiRadiologyCariesPanel } from '../../clinical-ai/AiRadiologyCariesPanel';
import { DoctorPatientTriageHistoryCard } from '../../clinical-ai/DoctorPatientTriageHistoryCard';
import { Plus, ShieldAlert, Sparkles } from 'lucide-react';

interface DoctorPatientOdontogramTabProps {
  patientId: number;
}

export const DoctorPatientOdontogramTab: React.FC<DoctorPatientOdontogramTabProps> = ({ patientId }) => {
  const queryClient = useQueryClient();
  const [selectedTooth, setSelectedTooth] = useState<number>(16);
  const [isFindingModalOpen, setIsFindingModalOpen] = useState<boolean>(false);
  const [showAiPanel, setShowAiPanel] = useState<boolean>(true);

  const { data: findings = [], isLoading, isError, error } = useQuery({
    queryKey: ['clinical-odontogram', patientId],
    queryFn: () => clinicalApi.getOdontogramFindings(patientId),
    enabled: patientId > 0,
  });

  const createFindingMutation = useMutation({
    mutationFn: (data: ToothFindingCreate) => clinicalApi.createToothFinding(patientId, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['clinical-odontogram', patientId] });
      queryClient.invalidateQueries({ queryKey: ['clinical-history', patientId] });
      setIsFindingModalOpen(false);
    },
  });

  const deleteFindingMutation = useMutation({
    mutationFn: (findingId: number) => clinicalApi.deleteToothFinding(patientId, findingId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['clinical-odontogram', patientId] });
      queryClient.invalidateQueries({ queryKey: ['clinical-history', patientId] });
    },
  });

  if (isLoading) {
    return (
      <div className="flex items-center justify-center p-12 text-gray-500 text-sm gap-2">
        <Spinner className="w-5 h-5 text-emerald-600" />
        <span>Odontogram ve diş bulguları yükleniyor...</span>
      </div>
    );
  }

  if (isError) {
    return (
      <div className="p-6 bg-red-50 text-red-700 rounded-xl text-sm border border-red-200 flex items-center gap-2">
        <ShieldAlert className="w-5 h-5 shrink-0" />
        <span>Diş bulguları yüklenemedi: {(error as any)?.response?.data?.detail || 'Bilinmeyen hata'}</span>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 bg-white p-4 rounded-xl border border-gray-200">
        <div>
          <h2 className="text-lg font-bold text-gray-900">Diş Şeması (Odontogram) & Klinik Bulgular</h2>
          <p className="text-xs text-gray-500 mt-0.5">
            Hastanın tüm diş durumlarını inceleyin, yeni bulgu ekleyin veya mevcut kaydı güncelleyin.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2 self-start sm:self-auto">
          <Button
            variant={showAiPanel ? 'primary' : 'outline'}
            onClick={() => setShowAiPanel(!showAiPanel)}
            className="gap-1.5"
          >
            <Sparkles className="w-4 h-4" />
            <span>{showAiPanel ? 'AI Radyolojiyi Gizle' : 'AI Çürük Tespiti'}</span>
          </Button>
          <Button
            onClick={() => setIsFindingModalOpen(true)}
            className="bg-emerald-600 hover:bg-emerald-700 text-white gap-1.5"
          >
            <Plus className="w-4 h-4" />
            <span>+ Yeni Bulgu Ekle (Diş #{selectedTooth})</span>
          </Button>
        </div>
      </div>

      {showAiPanel && (
        <AiRadiologyCariesPanel patientId={patientId} allowApplyToOdontogram={true} />
      )}

      <DoctorPatientTriageHistoryCard patientId={patientId} />

      <div className="bg-white p-4 rounded-xl border border-gray-200 shadow-xs">
        <OdontogramChart
          findings={findings}
          onSelectTooth={(toothNum) => setSelectedTooth(toothNum)}
          onAddFinding={(toothNum) => {
            setSelectedTooth(toothNum);
            setIsFindingModalOpen(true);
          }}
          onDeleteFinding={(findingId) => {
            if (window.confirm('Bu diş bulgusunu silmek istediğinize emin misiniz?')) {
              deleteFindingMutation.mutate(findingId);
            }
          }}
        />
      </div>

      <FindingFormModal
        isOpen={isFindingModalOpen}
        onClose={() => setIsFindingModalOpen(false)}
        onSubmit={async (data) => {
          await createFindingMutation.mutateAsync(data);
        }}
        initialToothNumber={selectedTooth}
        isLoading={createFindingMutation.isPending}
      />
    </div>
  );
};

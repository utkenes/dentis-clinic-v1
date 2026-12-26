import React, { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { Modal } from '../../components/ui/Modal';
import { Tabs } from '../../components/ui/Tabs';
import { Button } from '../../components/ui/Button';
import { Badge } from '../../components/ui/Badge';
import { Spinner } from '../../components/ui/Spinner';
import { Patient, Doctor, Service } from '../../types';
import {
  ToothFindingCreate,
  TreatmentPlan,
  TreatmentPlanItem,
  TreatmentPlanItemStatus,
  TreatmentPlanItemCreate,
  ClinicalProcedureCreate,
  ClinicalNoteCreate,
  ClinicalNote,
} from '../../types/clinical';
import { clinicalApi } from '../../lib/api/clinicalApi';
import { doctorsApi } from '../../lib/api/doctorsApi';
import { servicesApi } from '../../lib/api/servicesApi';
import { OdontogramChart } from './OdontogramChart';
import { FindingFormModal } from './FindingFormModal';
import { TreatmentPlanModal } from './TreatmentPlanModal';
import { ClinicalNoteModal } from './ClinicalNoteModal';
import { ProcedureModal } from './ProcedureModal';
import { AiRadiologyCariesPanel } from '../clinical-ai/AiRadiologyCariesPanel';
import { DoctorPatientTriageHistoryCard } from '../clinical-ai/DoctorPatientTriageHistoryCard';
import {
  Activity,
  FileText,
  Clock,
  Plus,
  ShieldCheck,
  CheckCircle,
  FileSpreadsheet,
} from 'lucide-react';

interface ClinicalWorkspaceModalProps {
  patient: Patient | null;
  isOpen: boolean;
  onClose: () => void;
}

export const ClinicalWorkspaceModal: React.FC<ClinicalWorkspaceModalProps> = ({
  patient,
  isOpen,
  onClose,
}) => {
  const queryClient = useQueryClient();
  const [activeTab, setActiveTab] = useState<string>('odontogram');

  // Modal control states
  const [isFindingModalOpen, setIsFindingModalOpen] = useState<boolean>(false);
  const [selectedToothForFinding, setSelectedToothForFinding] = useState<number>(16);

  const [selectedPlanForModal, setSelectedPlanForModal] = useState<TreatmentPlan | null>(null);
  const [isPlanModalOpen, setIsPlanModalOpen] = useState<boolean>(false);

  const [isNoteModalOpen, setIsNoteModalOpen] = useState<boolean>(false);
  const [editingNote, setEditingNote] = useState<ClinicalNote | null>(null);

  const [isProcedureModalOpen, setIsProcedureModalOpen] = useState<boolean>(false);
  const [linkedItemForProcedure, setLinkedItemForProcedure] = useState<TreatmentPlanItem | null>(null);

  const patientId = patient?.id || 0;

  // Data queries
  const { data: findings = [], isLoading: isFindingsLoading } = useQuery({
    queryKey: ['clinical-odontogram', patientId],
    queryFn: () => clinicalApi.getOdontogramFindings(patientId),
    enabled: isOpen && patientId > 0,
  });

  const { data: plans = [], isLoading: isPlansLoading } = useQuery({
    queryKey: ['clinical-treatment-plans', patientId],
    queryFn: () => clinicalApi.getTreatmentPlans(patientId),
    enabled: isOpen && patientId > 0,
  });

  const { data: notes = [], isLoading: isNotesLoading } = useQuery({
    queryKey: ['clinical-notes', patientId],
    queryFn: () => clinicalApi.getClinicalNotes(patientId),
    enabled: isOpen && patientId > 0,
  });

  const { data: procedures = [] } = useQuery({
    queryKey: ['clinical-procedures', patientId],
    queryFn: () => clinicalApi.getClinicalProcedures(patientId),
    enabled: isOpen && patientId > 0,
  });

  const { data: historyData, isLoading: isHistoryLoading } = useQuery({
    queryKey: ['clinical-history', patientId],
    queryFn: () => clinicalApi.getClinicalHistory(patientId),
    enabled: isOpen && patientId > 0,
  });

  const { data: doctors = [] } = useQuery<Doctor[]>({
    queryKey: ['doctors'],
    queryFn: () => doctorsApi.getDoctors(),
    enabled: isOpen,
  });

  const { data: services = [] } = useQuery<Service[]>({
    queryKey: ['services'],
    queryFn: () => servicesApi.getServices(),
    enabled: isOpen,
  });

  const invalidateAllClinical = () => {
    queryClient.invalidateQueries({ queryKey: ['clinical-odontogram', patientId] });
    queryClient.invalidateQueries({ queryKey: ['clinical-treatment-plans', patientId] });
    queryClient.invalidateQueries({ queryKey: ['clinical-notes', patientId] });
    queryClient.invalidateQueries({ queryKey: ['clinical-procedures', patientId] });
    queryClient.invalidateQueries({ queryKey: ['clinical-history', patientId] });
  };

  // Mutations
  const createFindingMutation = useMutation({
    mutationFn: (data: ToothFindingCreate) => clinicalApi.createToothFinding(patientId, data),
    onSuccess: () => invalidateAllClinical(),
  });

  const deleteFindingMutation = useMutation({
    mutationFn: (findingId: number) => clinicalApi.deleteToothFinding(patientId, findingId),
    onSuccess: () => invalidateAllClinical(),
  });

  const createPlanMutation = useMutation({
    mutationFn: (data: { title: string; description?: string }) =>
      clinicalApi.createTreatmentPlan(patientId, { title: data.title, description: data.description }),
    onSuccess: (newPlan) => {
      invalidateAllClinical();
      setSelectedPlanForModal(newPlan);
    },
  });

  const addPlanItemMutation = useMutation({
    mutationFn: (data: { planId: number; itemData: TreatmentPlanItemCreate }) =>
      clinicalApi.addTreatmentPlanItem(patientId, data.planId, data.itemData),
    onSuccess: async () => {
      invalidateAllClinical();
      if (selectedPlanForModal) {
        const updatedPlans = await clinicalApi.getTreatmentPlans(patientId);
        const ref = updatedPlans.find((p) => p.id === selectedPlanForModal.id);
        if (ref) setSelectedPlanForModal(ref);
      }
    },
  });

  const updatePlanItemStatusMutation = useMutation({
    mutationFn: (data: { planId: number; itemId: number; status: TreatmentPlanItemStatus }) =>
      clinicalApi.updateTreatmentPlanItem(patientId, data.planId, data.itemId, { status: data.status }),
    onSuccess: async () => {
      invalidateAllClinical();
      if (selectedPlanForModal) {
        const updatedPlans = await clinicalApi.getTreatmentPlans(patientId);
        const ref = updatedPlans.find((p) => p.id === selectedPlanForModal.id);
        if (ref) setSelectedPlanForModal(ref);
      }
    },
  });

  const deletePlanItemMutation = useMutation({
    mutationFn: (data: { planId: number; itemId: number }) =>
      clinicalApi.deleteTreatmentPlanItem(patientId, data.planId, data.itemId),
    onSuccess: async () => {
      invalidateAllClinical();
      if (selectedPlanForModal) {
        const updatedPlans = await clinicalApi.getTreatmentPlans(patientId);
        const ref = updatedPlans.find((p) => p.id === selectedPlanForModal.id);
        if (ref) setSelectedPlanForModal(ref);
      }
    },
  });

  const createNoteMutation = useMutation({
    mutationFn: (data: ClinicalNoteCreate) => clinicalApi.createClinicalNote(patientId, data),
    onSuccess: () => invalidateAllClinical(),
  });

  const createProcedureMutation = useMutation({
    mutationFn: (data: ClinicalProcedureCreate) => clinicalApi.recordClinicalProcedure(patientId, data),
    onSuccess: () => invalidateAllClinical(),
  });

  if (!patient) return null;

  const tabs = [
    { id: 'overview', label: 'Genel Bakış' },
    { id: 'odontogram', label: `Odontogram (${findings.length})` },
    { id: 'ai_radiology', label: '🤖 AI Çürük Tespiti' },
    { id: 'treatment_plans', label: `Tedavi Planları (${plans.length})` },
    { id: 'notes', label: `Klinik Notlar (${notes.length})` },
    { id: 'history', label: 'Klinik Geçmiş (Tarihçe)' },
  ];

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title={`Klinik Hasta Dosyası - ${patient.first_name} ${patient.last_name}`}
      maxWidth="2xl"
    >
      <div className="space-y-5">
        {/* Patient Subheader */}
        <div className="flex flex-wrap items-center justify-between gap-3 bg-slate-900 text-white p-3.5 rounded-xl shadow-md">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-full bg-sky-500 text-white flex items-center justify-center font-bold text-base shadow-xs">
              {patient.first_name[0]}{patient.last_name[0]}
            </div>
            <div>
              <h3 className="font-bold text-sm text-white">{`${patient.first_name} ${patient.last_name}`}</h3>
              <p className="text-xs text-slate-300">Hasta ID #{patient.id} • Tel: {patient.phone} • {patient.email}</p>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <Badge variant="info" className="bg-sky-500/20 text-sky-200 border-sky-400/30">
              <ShieldCheck className="w-3.5 h-3.5 mr-1 inline" /> Klinik Kaydı Aktif
            </Badge>
          </div>
        </div>

        {/* Tab Navigation */}
        <Tabs tabs={tabs} activeTab={activeTab} onChange={setActiveTab} />

        {/* TAB 1: OVERVIEW */}
        {activeTab === 'overview' && (
          <div className="space-y-5">
            <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-4 gap-3">
              <div className="bg-white border border-gray-200 p-3.5 rounded-xl space-y-1 shadow-2xs">
                <p className="text-[11px] font-semibold text-gray-500 uppercase">Kayıtlı Bulgular</p>
                <div className="flex items-center justify-between">
                  <span className="text-xl font-bold text-gray-900">{findings.length}</span>
                  <Activity className="w-5 h-5 text-sky-600" />
                </div>
              </div>

              <div className="bg-white border border-gray-200 p-3.5 rounded-xl space-y-1 shadow-2xs">
                <p className="text-[11px] font-semibold text-gray-500 uppercase">Tedavi Planları</p>
                <div className="flex items-center justify-between">
                  <span className="text-xl font-bold text-gray-900">{plans.length}</span>
                  <FileSpreadsheet className="w-5 h-5 text-indigo-600" />
                </div>
              </div>

              <div className="bg-white border border-gray-200 p-3.5 rounded-xl space-y-1 shadow-2xs">
                <p className="text-[11px] font-semibold text-gray-500 uppercase">Tamamlanan İşlemler</p>
                <div className="flex items-center justify-between">
                  <span className="text-xl font-bold text-gray-900">{procedures.length}</span>
                  <CheckCircle className="w-5 h-5 text-emerald-600" />
                </div>
              </div>

              <div className="bg-white border border-gray-200 p-3.5 rounded-xl space-y-1 shadow-2xs">
                <p className="text-[11px] font-semibold text-gray-500 uppercase">Klinik Notlar</p>
                <div className="flex items-center justify-between">
                  <span className="text-xl font-bold text-gray-900">{notes.length}</span>
                  <FileText className="w-5 h-5 text-amber-600" />
                </div>
              </div>
            </div>

            {/* Quick Actions */}
            <div className="flex flex-wrap gap-2 pt-2">
              <Button
                variant="primary"
                size="sm"
                onClick={() => {
                  setSelectedToothForFinding(16);
                  setIsFindingModalOpen(true);
                }}
                className="text-xs"
              >
                <Plus className="w-3.5 h-3.5 mr-1" /> Diş Bulgusu Ekle
              </Button>

              <Button
                variant="outline"
                size="sm"
                onClick={() => {
                  setSelectedPlanForModal(null);
                  setIsPlanModalOpen(true);
                }}
                className="text-xs"
              >
                <Plus className="w-3.5 h-3.5 mr-1" /> Tedavi Planı Başlat
              </Button>

              <Button
                variant="outline"
                size="sm"
                onClick={() => {
                  setEditingNote(null);
                  setIsNoteModalOpen(true);
                }}
                className="text-xs"
              >
                <Plus className="w-3.5 h-3.5 mr-1" /> Klinik Not Ekle
              </Button>

              <Button
                variant="secondary"
                size="sm"
                onClick={() => {
                  setLinkedItemForProcedure(null);
                  setIsProcedureModalOpen(true);
                }}
                className="text-xs"
              >
                <Plus className="w-3.5 h-3.5 mr-1" /> Gerçekleştirilen İşlem Kaydet
              </Button>
            </div>
          </div>
        )}

        {/* TAB 2: ODONTOGRAM */}
        {activeTab === 'odontogram' && (
          <div>
            {isFindingsLoading ? (
              <div className="py-12 text-center"><Spinner size="lg" /></div>
            ) : (
              <OdontogramChart
                findings={findings}
                onSelectTooth={(toothNum) => setSelectedToothForFinding(toothNum)}
                onAddFinding={(toothNum) => {
                  setSelectedToothForFinding(toothNum);
                  setIsFindingModalOpen(true);
                }}
                onDeleteFinding={(findingId) => deleteFindingMutation.mutate(findingId)}
              />
            )}
          </div>
        )}

        {/* TAB 2.5: AI RADIOLOGY & CARIES DETECTION */}
        {activeTab === 'ai_radiology' && (
          <div className="space-y-4">
            <AiRadiologyCariesPanel patientId={patientId} allowApplyToOdontogram={true} />
            <DoctorPatientTriageHistoryCard patientId={patientId} />
          </div>
        )}

        {/* TAB 3: TREATMENT PLANS */}
        {activeTab === 'treatment_plans' && (
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <div>
                <h4 className="text-sm font-bold text-gray-900">Hasta Tedavi Planları</h4>
                <p className="text-xs text-gray-500">Önerilen tedavileri, onay durumlarını ve aşamalarını yönetin.</p>
              </div>
              <Button
                variant="primary"
                size="sm"
                onClick={() => {
                  setSelectedPlanForModal(null);
                  setIsPlanModalOpen(true);
                }}
                className="text-xs"
              >
                <Plus className="w-3.5 h-3.5 mr-1" /> Yeni Tedavi Planı
              </Button>
            </div>

            {isPlansLoading ? (
              <div className="py-12 text-center"><Spinner size="lg" /></div>
            ) : plans.length > 0 ? (
              <div className="space-y-3">
                {plans.map((plan) => (
                  <div
                    key={plan.id}
                    className="bg-white border border-gray-200 rounded-xl p-4 flex items-center justify-between gap-3 shadow-2xs hover:border-sky-300 transition-colors"
                  >
                    <div className="space-y-1">
                      <div className="flex items-center gap-2">
                        <h5 className="text-sm font-bold text-gray-900">{plan.title}</h5>
                        <Badge variant={plan.status === 'COMPLETED' ? 'success' : 'info'}>
                          {plan.status}
                        </Badge>
                        <span className="text-xs text-gray-500">({plan.items.length} işlem adımı)</span>
                      </div>
                      {plan.description && <p className="text-xs text-gray-600">{plan.description}</p>}
                      <p className="text-[11px] text-gray-400">
                        Oluşturulma: {new Date(plan.created_at).toLocaleDateString('tr-TR')}
                      </p>
                    </div>

                    <Button
                      variant="outline"
                      size="sm"
                      onClick={() => {
                        setSelectedPlanForModal(plan);
                        setIsPlanModalOpen(true);
                      }}
                      className="text-xs"
                    >
                      Planı Yönet / Adımları Gör
                    </Button>
                  </div>
                ))}
              </div>
            ) : (
              <div className="bg-slate-50 border border-dashed border-gray-300 rounded-xl p-8 text-center text-xs text-gray-500">
                Bu hasta için henüz oluşturulmuş tedavi planı bulunmuyor.
              </div>
            )}
          </div>
        )}

        {/* TAB 4: CLINICAL NOTES */}
        {activeTab === 'notes' && (
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <div>
                <h4 className="text-sm font-bold text-gray-900">Klinik Notlar</h4>
                <p className="text-xs text-gray-500">Hekim muayene, teşhis ve takip notları.</p>
              </div>
              <Button
                variant="primary"
                size="sm"
                onClick={() => {
                  setEditingNote(null);
                  setIsNoteModalOpen(true);
                }}
                className="text-xs"
              >
                <Plus className="w-3.5 h-3.5 mr-1" /> Not Ekle
              </Button>
            </div>

            {isNotesLoading ? (
              <div className="py-12 text-center"><Spinner size="lg" /></div>
            ) : notes.length > 0 ? (
              <div className="space-y-3">
                {notes.map((note) => (
                  <div key={note.id} className="bg-white border border-gray-200 rounded-xl p-4 space-y-2 shadow-2xs">
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-2">
                        <Badge variant="warning">{note.note_type}</Badge>
                        <span className="text-xs text-gray-400 flex items-center gap-1">
                          <Clock className="w-3 h-3" /> {new Date(note.created_at).toLocaleString('tr-TR')}
                        </span>
                      </div>
                    </div>
                    <p className="text-xs text-gray-800 whitespace-pre-wrap">{note.content}</p>
                  </div>
                ))}
              </div>
            ) : (
              <div className="bg-slate-50 border border-dashed border-gray-300 rounded-xl p-8 text-center text-xs text-gray-500">
                Henüz eklenmiş klinik not bulunmuyor.
              </div>
            )}
          </div>
        )}

        {/* TAB 5: HISTORY TIMELINE */}
        {activeTab === 'history' && (
          <div className="space-y-4">
            <div>
              <h4 className="text-sm font-bold text-gray-900">Kronolojik Klinik Geçmiş (Timeline)</h4>
              <p className="text-xs text-gray-500">Tüm bulgular, tedavi planları, gerçekleşen işlemler ve notlar kronolojik olarak derlenmiştir.</p>
            </div>

            {isHistoryLoading ? (
              <div className="py-12 text-center"><Spinner size="lg" /></div>
            ) : historyData?.items && historyData.items.length > 0 ? (
              <div className="relative border-l-2 border-slate-200 ml-4 space-y-4 py-2">
                {historyData.items.map((item) => (
                  <div key={item.id} className="relative pl-6">
                    <span className="absolute -left-[9px] top-1 w-4 h-4 rounded-full bg-sky-600 border-2 border-white shadow-xs" />
                    <div className="bg-white border border-gray-200 rounded-xl p-3.5 space-y-1 shadow-2xs">
                      <div className="flex items-center justify-between">
                        <span className="text-xs font-bold text-gray-900">{item.title}</span>
                        <span className="text-[11px] text-gray-400">
                          {new Date(item.date).toLocaleString('tr-TR')}
                        </span>
                      </div>
                      {item.description && <p className="text-xs text-gray-600">{item.description}</p>}
                      {item.actor_name && (
                        <p className="text-[10px] text-gray-400">Yapan/İşleyen: {item.actor_name}</p>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <div className="bg-slate-50 border border-dashed border-gray-300 rounded-xl p-8 text-center text-xs text-gray-500">
                Klinik geçmiş verisi bulunamadı.
              </div>
            )}
          </div>
        )}
      </div>

      {/* Sub-modals */}
      <FindingFormModal
        isOpen={isFindingModalOpen}
        onClose={() => setIsFindingModalOpen(false)}
        onSubmit={async (data) => {
          await createFindingMutation.mutateAsync(data);
        }}
        initialToothNumber={selectedToothForFinding}
      />

      <TreatmentPlanModal
        isOpen={isPlanModalOpen}
        onClose={() => setIsPlanModalOpen(false)}
        plan={selectedPlanForModal}
        services={services}
        onCreatePlan={async (title, description) => {
          await createPlanMutation.mutateAsync({ title, description });
        }}
        onAddItem={async (planId, itemData) => {
          await addPlanItemMutation.mutateAsync({ planId, itemData });
        }}
        onUpdateItemStatus={async (planId, itemId, status) => {
          await updatePlanItemStatusMutation.mutateAsync({ planId, itemId, status });
        }}
        onDeleteItem={async (planId, itemId) => {
          await deletePlanItemMutation.mutateAsync({ planId, itemId });
        }}
        onOpenProcedureModal={(item) => {
          setLinkedItemForProcedure(item);
          setIsPlanModalOpen(false);
          setIsProcedureModalOpen(true);
        }}
      />

      <ClinicalNoteModal
        isOpen={isNoteModalOpen}
        onClose={() => setIsNoteModalOpen(false)}
        onSubmit={async (data) => {
          await createNoteMutation.mutateAsync(data);
        }}
        editingNote={editingNote}
      />

      <ProcedureModal
        isOpen={isProcedureModalOpen}
        onClose={() => setIsProcedureModalOpen(false)}
        onSubmit={async (data) => {
          await createProcedureMutation.mutateAsync(data);
        }}
        linkedItem={linkedItemForProcedure}
        doctors={doctors}
        services={services}
      />
    </Modal>
  );
};

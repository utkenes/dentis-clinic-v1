import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import {
  Calendar,
  AlertTriangle,
  FileText,
  Shield,
  Plus,
  ArrowLeft,
  Eye,
  RotateCw,
  ZoomIn,
  ZoomOut,
  Activity,
} from 'lucide-react';
import { doctorPatientsApi } from '../../lib/api/doctorPatientsApi';
import { PatientOverview, ClinicalDocument } from '../../types';
import { Badge } from '../../components/ui/Badge';
import { DoctorDocumentUploadModal } from './DoctorDocumentUploadModal';
import { DoctorQuickAppointmentModal } from './DoctorQuickAppointmentModal';
import { DoctorPatientTimelineTab } from './DoctorPatientTimelineTab';
import { PatientIntakeSummary } from '../../components/intake/PatientIntakeSummary';
import { DoctorPatientPrescriptionsTab } from './workspaceTabs/DoctorPatientPrescriptionsTab';
import { DoctorPatientInstructionsTab } from './workspaceTabs/DoctorPatientInstructionsTab';
import { DoctorPatientLabJobsTab } from './workspaceTabs/DoctorPatientLabJobsTab';
import { DoctorPatientRecallsTasksTab } from './workspaceTabs/DoctorPatientRecallsTasksTab';
import { DoctorPatientMaterialsTab } from './workspaceTabs/DoctorPatientMaterialsTab';
import { DoctorPatientOdontogramTab } from './workspaceTabs/DoctorPatientOdontogramTab';
import { ClinicalWorkspaceModal } from '../patients/ClinicalWorkspaceModal';

type ActiveTab =
  | 'overview'
  | 'odontogram'
  | 'appointments'
  | 'prescriptions'
  | 'instructions'
  | 'materials'
  | 'lab_jobs'
  | 'recalls_tasks'
  | 'clinical_history'
  | 'treatment_plans'
  | 'documents'
  | 'x_rays'
  | 'intake'
  | 'consents'
  | 'timeline';


export const DoctorPatientDetailPage: React.FC = () => {
  const { patientId } = useParams<{ patientId: string }>();
  const navigate = useNavigate();
  const idNum = Number(patientId);

  const [activeTab, setActiveTab] = useState<ActiveTab>('overview');
  const [overview, setOverview] = useState<PatientOverview | null>(null);
  const [loadingOverview, setLoadingOverview] = useState(true);
  const [overviewError, setOverviewError] = useState<string | null>(null);

  // Lazy tab states
  const [tabData, setTabData] = useState<Record<string, any>>({});
  const [tabLoading, setTabLoading] = useState<boolean>(false);

  // Modals
  const [isDocModalOpen, setIsDocModalOpen] = useState(false);
  const [isAppModalOpen, setIsAppModalOpen] = useState(false);
  const [isClinicalModalOpen, setIsClinicalModalOpen] = useState(false);

  const [selectedXRay, setSelectedXRay] = useState<ClinicalDocument | null>(null);
  const [xRayZoom, setXRayZoom] = useState(1);
  const [xRayRotation, setXRayRotation] = useState(0);

  // Fetch Overview on mount
  useEffect(() => {
    if (!idNum) return;
    setLoadingOverview(true);
    doctorPatientsApi
      .getPatientOverview(idNum)
      .then((data) => setOverview(data))
      .catch((err) => setOverviewError(err.response?.data?.detail || 'Hasta bilgileri yüklenemedi.'))
      .finally(() => setLoadingOverview(false));
  }, [idNum]);

  // Lazy load tab data on tab change
  useEffect(() => {
    if (!idNum || activeTab === 'overview' || tabData[activeTab]) return;

    setTabLoading(true);
    let promise: Promise<any> | null = null;

    switch (activeTab) {
      case 'appointments':
        promise = doctorPatientsApi.getPatientAppointments(idNum);
        break;
      case 'clinical_history':
        promise = doctorPatientsApi.getPatientClinicalHistory(idNum);
        break;
      case 'treatment_plans':
        promise = doctorPatientsApi.getPatientTreatmentPlans(idNum);
        break;
      case 'documents':
        promise = doctorPatientsApi.getPatientDocuments(idNum);
        break;
      case 'x_rays':
        promise = doctorPatientsApi.getPatientXRays(idNum);
        break;
      case 'intake':
        promise = doctorPatientsApi.getPatientIntake(idNum);
        break;
      case 'consents':
        promise = doctorPatientsApi.getPatientConsents(idNum);
        break;
      case 'timeline':
        promise = doctorPatientsApi.getPatientTimeline(idNum);
        break;
    }

    if (!promise) {
      setTabLoading(false);
      return;
    }

    promise
      .then((res) => setTabData((prev) => ({ ...prev, [activeTab]: res })))
      .catch(() => {})
      .finally(() => setTabLoading(false));
  }, [activeTab, idNum]);

  if (loadingOverview) {
    return <div className="p-12 text-center text-gray-500 text-sm">Hasta detayları yükleniyor...</div>;
  }

  if (overviewError || !overview) {
    return (
      <div className="p-8 max-w-4xl mx-auto text-center space-y-4">
        <div className="p-4 bg-red-50 text-red-700 rounded-xl text-sm border border-red-200">
          {overviewError || 'Hasta kaydı bulunamadı.'}
        </div>
        <button
          onClick={() => navigate('/doctor/patients')}
          className="px-4 py-2 bg-gray-100 hover:bg-gray-200 text-gray-700 text-sm font-semibold rounded-lg"
        >
          Hastalarım Listesine Dön
        </button>
      </div>
    );
  }

  const tabs: { id: ActiveTab; label: string }[] = [
    { id: 'overview', label: 'Genel Bakış' },
    { id: 'odontogram', label: 'Odontogram & Bulgular' },
    { id: 'appointments', label: 'Randevular' },

    { id: 'prescriptions', label: 'Reçeteler' },
    { id: 'instructions', label: 'Bakım Talimatları' },
    { id: 'materials', label: 'Malzeme & Aletler' },
    { id: 'lab_jobs', label: 'Lab İşleri' },
    { id: 'recalls_tasks', label: 'Hatırlatma & Görevler' },
    { id: 'clinical_history', label: 'Klinik Geçmiş' },
    { id: 'treatment_plans', label: 'Tedavi Planları' },
    { id: 'documents', label: 'Dokümanlar' },
    { id: 'x_rays', label: 'Röntgen Galerisi' },
    { id: 'intake', label: 'Anamnez / Intake' },
    { id: 'consents', label: 'Onam Formları' },
    { id: 'timeline', label: 'Zaman Çizelgesi' },
  ];


  return (
    <div className="p-6 max-w-7xl mx-auto space-y-6">
      {/* Top Bar Navigation & Actions */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <button
            onClick={() => navigate('/doctor/patients')}
            className="p-2 text-gray-500 hover:text-gray-900 hover:bg-gray-100 rounded-lg transition-colors"
          >
            <ArrowLeft className="w-5 h-5" />
          </button>
          <div>
            <h1 className="text-2xl font-bold text-gray-900">
              {overview.first_name} {overview.last_name}
            </h1>
            <p className="text-xs text-gray-500 mt-0.5 flex items-center gap-3">
              <span>{overview.phone}</span>
              {overview.email && <span>• {overview.email}</span>}
              {overview.date_of_birth && <span>• Doğum: {overview.date_of_birth}</span>}
            </p>
          </div>
        </div>

        {/* Quick Action Buttons */}
        <div className="flex flex-wrap items-center gap-2">
          <button
            onClick={() => setIsClinicalModalOpen(true)}
            className="flex items-center gap-1.5 px-3.5 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg text-xs font-semibold shadow-xs transition-colors"
          >
            <Activity className="w-4 h-4" />
            <span>Klinik Dosya (Tam Yetkili Şema)</span>
          </button>
          <button
            onClick={() => setIsDocModalOpen(true)}
            className="flex items-center gap-1.5 px-3 py-2 bg-emerald-600 hover:bg-emerald-700 text-white rounded-lg text-xs font-semibold shadow-xs transition-colors"
          >
            <Plus className="w-4 h-4" />
            <span>+ Belge / Röntgen Ekle</span>
          </button>
          <button
            onClick={() => setIsAppModalOpen(true)}
            className="flex items-center gap-1.5 px-3 py-2 bg-white border border-gray-200 hover:bg-gray-50 text-gray-700 rounded-lg text-xs font-semibold transition-colors"
          >
            <Calendar className="w-4 h-4" />
            <span>+ Hızlı Randevu</span>
          </button>
        </div>

      </div>

      {/* Prominent Medical Warning Alert (If any warnings exist) */}
      {overview.medical_warnings && overview.medical_warnings.length > 0 && (
        <div className="p-4 bg-amber-50 border-2 border-amber-300 rounded-xl shadow-sm space-y-2">
          <div className="flex items-center gap-2 text-amber-900 font-bold text-sm">
            <AlertTriangle className="w-5 h-5 text-amber-600 shrink-0" />
            <span>KRİTİK MEDİKAL UYARILAR VE ALERJİ BİLGİSİ</span>
          </div>
          <ul className="list-disc list-inside text-xs font-semibold text-amber-800 space-y-1 pl-1">
            {overview.medical_warnings.map((warn, idx) => (
              <li key={idx}>{warn}</li>
            ))}
          </ul>
        </div>
      )}

      {/* Tab Navigation Header */}
      <div className="border-b border-gray-200 overflow-x-auto">
        <nav className="flex space-x-6">
          {tabs.map((t) => (
            <button
              key={t.id}
              onClick={() => setActiveTab(t.id)}
              className={`py-3 text-sm font-semibold border-b-2 whitespace-nowrap transition-colors ${
                activeTab === t.id
                  ? 'border-emerald-600 text-emerald-700'
                  : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
              }`}
            >
              {t.label}
            </button>
          ))}
        </nav>
      </div>

      {/* Tab Contents */}
      {activeTab === 'overview' && (
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          {/* Card 1: Medical Risk Summary */}
          <div className="bg-white p-5 rounded-xl border border-gray-200 shadow-sm space-y-4">
            <h3 className="font-bold text-gray-900 text-sm flex items-center gap-2">
              <Shield className="w-4 h-4 text-emerald-600" />
              <span>Sağlık Özeti & Anamnez</span>
            </h3>
            <div className="space-y-3 text-xs text-gray-600">
              <div>
                <span className="font-semibold text-gray-700 block">Alerjiler:</span>
                <span className={overview.allergies ? 'text-amber-700 font-medium' : 'text-gray-400'}>
                  {overview.allergies || 'Bilinen alerji yok'}
                </span>
              </div>
              <div>
                <span className="font-semibold text-gray-700 block">Özel Durumlar:</span>
                <span className={overview.special_conditions ? 'text-amber-700 font-medium' : 'text-gray-400'}>
                  {overview.special_conditions || 'Belirtilmedi'}
                </span>
              </div>
              <div>
                <span className="font-semibold text-gray-700 block">Kullandığı İlaçlar:</span>
                <span className="text-gray-900">{overview.medications || 'Yok / Belirtilmedi'}</span>
              </div>
              <div>
                <span className="font-semibold text-gray-700 block">Anamnez Form Durumu:</span>
                <span className="inline-block mt-0.5 px-2 py-0.5 rounded bg-emerald-100 text-emerald-800 font-semibold">
                  {overview.latest_intake_status}
                </span>
              </div>
            </div>
          </div>

          {/* Card 2: Next Appointment */}
          <div className="bg-white p-5 rounded-xl border border-gray-200 shadow-sm space-y-4">
            <h3 className="font-bold text-gray-900 text-sm flex items-center gap-2">
              <Calendar className="w-4 h-4 text-emerald-600" />
              <span>Gelecek Randevu Bilgisi</span>
            </h3>
            {overview.next_appointment ? (
              <div className="p-3 bg-emerald-50 border border-emerald-100 rounded-lg text-xs space-y-1.5">
                <div className="font-semibold text-emerald-900 text-sm">
                  {new Date(overview.next_appointment.start_datetime).toLocaleDateString('tr-TR', {
                    weekday: 'long',
                    day: 'numeric',
                    month: 'long',
                    year: 'numeric',
                    hour: '2-digit',
                    minute: '2-digit',
                  })}
                </div>
                <div className="text-emerald-700">Durum: {overview.next_appointment.status}</div>
              </div>
            ) : (
              <div className="text-xs text-gray-400">Planlanmış gelecek randevusu bulunmuyor.</div>
            )}
          </div>

          {/* Card 3: Treatment Plan Summary */}
          <div className="bg-white p-5 rounded-xl border border-gray-200 shadow-sm space-y-4">
            <h3 className="font-bold text-gray-900 text-sm flex items-center gap-2">
              <Activity className="w-4 h-4 text-emerald-600" />
              <span>Aktif Tedavi Planı</span>
            </h3>
            {overview.active_treatment_plan_summary ? (
              <div className="p-3 bg-blue-50 border border-blue-100 rounded-lg text-xs text-blue-900 font-medium">
                {overview.active_treatment_plan_summary}
              </div>
            ) : (
              <div className="text-xs text-gray-400">Devam eden aktif tedavi planı bulunmuyor.</div>
            )}
          </div>
        </div>
      )}

      {/* Lazy Loaded Tab Contents */}
      {activeTab !== 'overview' && (
        <div className="bg-white border border-gray-200 rounded-xl p-6 shadow-sm min-h-[300px]">
          {tabLoading ? (
            <div className="py-12 text-center text-gray-400 text-sm">Veriler lazy load ediliyor...</div>
          ) : (
            <>
              {activeTab === 'odontogram' && (
                <DoctorPatientOdontogramTab patientId={idNum} />
              )}

              {activeTab === 'x_rays' && (

                <div className="space-y-4">
                  <h3 className="font-bold text-gray-900 text-base">Röntgen / Dental Görüntüleme Galerisi</h3>
                  {(!tabData.x_rays || tabData.x_rays.length === 0) ? (
                    <p className="text-xs text-gray-400 py-6">Röntgen belgesi bulunmuyor.</p>
                  ) : (
                    <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                      {tabData.x_rays.map((doc: ClinicalDocument) => (
                        <div
                          key={doc.id}
                          onClick={() => {
                            setSelectedXRay(doc);
                            setXRayZoom(1);
                            setXRayRotation(0);
                          }}
                          className="border border-gray-200 rounded-xl p-3 bg-gray-50 hover:bg-emerald-50/50 hover:border-emerald-300 cursor-pointer transition-all space-y-2 group"
                        >
                          <div className="aspect-square bg-gray-900 rounded-lg flex items-center justify-center text-white overflow-hidden relative">
                            {doc.mime_type.startsWith('image/') ? (
                              <div className="text-xs text-emerald-400 font-bold p-2 text-center">
                                [SENTETİK DEMO RÖNTGEN VISUAL]
                                <div className="text-[10px] text-gray-300 font-normal mt-1">{doc.title}</div>
                              </div>
                            ) : (
                              <FileText className="w-10 h-10 text-gray-400" />
                            )}
                            <div className="absolute inset-0 bg-black/40 opacity-0 group-hover:opacity-100 transition-opacity flex items-center justify-center">
                              <Eye className="w-6 h-6 text-white" />
                            </div>
                          </div>
                          <div className="text-xs font-bold text-gray-900 truncate">{doc.title}</div>
                          <div className="text-[11px] text-gray-500 flex justify-between">
                            <span>{doc.document_type}</span>
                            {doc.tooth_number && <span className="font-semibold text-emerald-700">Diş: #{doc.tooth_number}</span>}
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              )}

              {activeTab === 'intake' && (
                <PatientIntakeSummary
                  intake={tabData.intake?.intake !== undefined ? tabData.intake.intake : tabData.intake}
                  warnings={tabData.intake?.warnings}
                />
              )}

              {activeTab === 'appointments' && (
                <div className="space-y-4 text-xs">
                  <h3 className="font-bold text-gray-900 text-sm border-b pb-2">Geçmiş & Gelecek Randevular</h3>
                  {!tabData.appointments || tabData.appointments.length === 0 ? (
                    <p className="text-gray-400 italic py-6">Kayıtlı randevu bulunmuyor.</p>
                  ) : (
                    <div className="space-y-2">
                      {tabData.appointments.map((app: any) => (
                        <div key={app.id} className="p-3 bg-gray-50 border rounded-xl flex justify-between items-center">
                          <div className="space-y-1">
                            <span className="font-bold text-gray-900">
                              {new Date(app.start_datetime).toLocaleString('tr-TR')}
                            </span>
                            {app.notes && <p className="text-gray-600">{app.notes}</p>}
                          </div>
                          <Badge variant={app.status === 'CONFIRMED' ? 'success' : 'info'}>{app.status}</Badge>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              )}

              {activeTab === 'clinical_history' && (
                <div className="space-y-4 text-xs">
                  <h3 className="font-bold text-gray-900 text-sm border-b pb-2">Klinik Notlar & Yapılan İşlemler</h3>
                  {!tabData.clinical_history || (tabData.clinical_history.notes?.length === 0 && tabData.clinical_history.procedures?.length === 0) ? (
                    <p className="text-gray-400 italic py-6">Kayıtlı klinik not veya işlem bulunmuyor.</p>
                  ) : (
                    <div className="space-y-3">
                      {tabData.clinical_history.notes?.map((n: any) => (
                        <div key={n.id} className="p-3 bg-sky-50/50 border border-sky-100 rounded-xl space-y-1">
                          <div className="flex justify-between font-bold text-sky-900">
                            <span>Klinik Notu</span>
                            <span className="text-[11px] text-gray-500">{new Date(n.created_at).toLocaleString('tr-TR')}</span>
                          </div>
                          <p className="text-gray-800">{n.content}</p>
                        </div>
                      ))}
                      {tabData.clinical_history.procedures?.map((proc: any) => (
                        <div key={proc.id} className="p-3 bg-emerald-50/50 border border-emerald-100 rounded-xl space-y-1">
                          <div className="flex justify-between font-bold text-emerald-900">
                            <span>İşlem: {proc.procedure_name}</span>
                            {proc.tooth_number && <Badge variant="info">Diş: #{proc.tooth_number}</Badge>}
                          </div>
                          {proc.notes && <p className="text-gray-700">{proc.notes}</p>}
                          <p className="text-[10px] text-gray-400">
                            Tarih: {new Date(proc.performed_at).toLocaleString('tr-TR')}
                          </p>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              )}

              {activeTab === 'treatment_plans' && (
                <div className="space-y-4 text-xs">
                  <h3 className="font-bold text-gray-900 text-sm border-b pb-2">Tedavi Planları</h3>
                  {!tabData.treatment_plans || tabData.treatment_plans.length === 0 ? (
                    <p className="text-gray-400 italic py-6">Aktif veya taslak tedavi planı bulunmuyor.</p>
                  ) : (
                    <div className="space-y-3">
                      {tabData.treatment_plans.map((plan: any) => (
                        <div key={plan.id} className="p-4 border rounded-xl bg-white space-y-2">
                          <div className="flex justify-between items-center border-b pb-2">
                            <span className="font-bold text-gray-900 text-sm">Tedavi Planı #{plan.id}</span>
                            <Badge variant={plan.status === 'ACTIVE' ? 'success' : 'info'}>{plan.status}</Badge>
                          </div>
                          {plan.items && plan.items.length > 0 && (
                            <div className="space-y-1">
                              {plan.items.map((it: any) => (
                                <div key={it.id} className="flex justify-between text-gray-700 bg-gray-50 p-2 rounded-md">
                                  <span>{it.procedure_name} {it.tooth_number && `(Diş #${it.tooth_number})`}</span>
                                  <span className="font-bold">{it.estimated_cost ? `${it.estimated_cost} ₺` : '-'}</span>
                                </div>
                              ))}
                            </div>
                          )}
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              )}

              {activeTab === 'documents' && (
                <div className="space-y-4 text-xs">
                  <h3 className="font-bold text-gray-900 text-sm border-b pb-2">Hasta Belgeleri & Raporlar</h3>
                  {!tabData.documents || tabData.documents.length === 0 ? (
                    <p className="text-gray-400 italic py-6">Kayıtlı belge bulunmuyor.</p>
                  ) : (
                    <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-3">
                      {tabData.documents.map((doc: any) => (
                        <div key={doc.id} className="p-3 border rounded-xl bg-gray-50 space-y-1">
                          <div className="flex items-center justify-between font-bold text-gray-900">
                            <span className="truncate">{doc.title}</span>
                            <Badge variant="info">{doc.document_type}</Badge>
                          </div>
                          <p className="text-gray-500 text-[11px]">{doc.file_name}</p>
                          <p className="text-gray-400 text-[10px]">Tarih: {doc.document_date}</p>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              )}

              {activeTab === 'consents' && (
                <div className="space-y-4 text-xs">
                  <h3 className="font-bold text-gray-900 text-sm border-b pb-2">Hasta Onam Formları</h3>
                  {!tabData.consents || tabData.consents.length === 0 ? (
                    <p className="text-gray-400 italic py-6">Kayıtlı onam belgesi bulunmuyor.</p>
                  ) : (
                    <div className="space-y-2">
                      {tabData.consents.map((con: any) => (
                        <div key={con.id} className="p-3 bg-gray-50 border rounded-xl flex justify-between items-center">
                          <div>
                            <span className="font-bold text-gray-900">{con.template_title || `Onam Formu #${con.id}`}</span>
                            {con.accepted_at && (
                              <p className="text-[11px] text-gray-500">Onay Tarihi: {new Date(con.accepted_at).toLocaleString('tr-TR')}</p>
                            )}
                          </div>
                          <Badge variant={con.status === 'ACCEPTED' ? 'success' : 'warning'}>{con.status}</Badge>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              )}

              {activeTab === 'timeline' && (
                <DoctorPatientTimelineTab patientId={idNum} />
              )}

              {activeTab === 'prescriptions' && (
                <DoctorPatientPrescriptionsTab patientId={idNum} />
              )}

              {activeTab === 'instructions' && (
                <DoctorPatientInstructionsTab patientId={idNum} />
              )}

              {activeTab === 'materials' && (
                <DoctorPatientMaterialsTab patientId={idNum} />
              )}

              {activeTab === 'lab_jobs' && (
                <DoctorPatientLabJobsTab patientId={idNum} />
              )}


              {activeTab === 'recalls_tasks' && (
                <DoctorPatientRecallsTasksTab patientId={idNum} />
              )}
            </>
          )}
        </div>
      )}

      {/* Interactive Fullscreen X-Ray Modal Viewer */}
      {selectedXRay && (
        <div className="fixed inset-0 bg-black/80 z-50 flex items-center justify-center p-4">
          <div className="bg-gray-900 text-white rounded-2xl w-full max-w-4xl max-h-[90vh] flex flex-col overflow-hidden shadow-2xl">
            <div className="p-4 bg-gray-800 flex items-center justify-between border-b border-gray-700">
              <div>
                <h3 className="font-bold text-sm text-white">{selectedXRay.title}</h3>
                <p className="text-xs text-gray-400">
                  Tür: {selectedXRay.document_type} {selectedXRay.tooth_number && `• Diş: #${selectedXRay.tooth_number}`}
                </p>
              </div>
              <div className="flex items-center gap-2">
                <button
                  onClick={() => setXRayZoom((z) => Math.min(z + 0.25, 3))}
                  className="p-2 hover:bg-gray-700 rounded-lg text-gray-300"
                >
                  <ZoomIn className="w-4 h-4" />
                </button>
                <button
                  onClick={() => setXRayZoom((z) => Math.max(z - 0.25, 0.5))}
                  className="p-2 hover:bg-gray-700 rounded-lg text-gray-300"
                >
                  <ZoomOut className="w-4 h-4" />
                </button>
                <button
                  onClick={() => setXRayRotation((r) => (r + 90) % 360)}
                  className="p-2 hover:bg-gray-700 rounded-lg text-gray-300"
                >
                  <RotateCw className="w-4 h-4" />
                </button>
                <button
                  onClick={() => setSelectedXRay(null)}
                  className="px-3 py-1 bg-red-600 hover:bg-red-700 text-xs font-bold rounded-lg ml-2"
                >
                  Kapat
                </button>
              </div>
            </div>

            <div className="flex-1 p-8 flex items-center justify-center overflow-auto bg-black">
              <div
                style={{
                  transform: `scale(${xRayZoom}) rotate(${xRayRotation}deg)`,
                  transition: 'transform 0.2s ease',
                }}
                className="max-w-full max-h-full border-2 border-emerald-500/40 p-8 rounded-xl bg-gray-950 text-center"
              >
                <div className="text-emerald-400 font-mono text-sm font-bold">
                  [ SENTETİK KANITLI DENTAL X-RAY GÖRÜNTÜLEYİCİ ]
                </div>
                <div className="text-xs text-gray-400 mt-2 font-mono">
                  Storage Key: {selectedXRay.storage_key}
                  <br />
                  SHA-256: {selectedXRay.checksum_sha256}
                </div>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Upload Document Modal */}
      {isDocModalOpen && (
        <DoctorDocumentUploadModal
          patientId={idNum}
          isOpen={isDocModalOpen}
          onClose={() => setIsDocModalOpen(false)}
          onSuccess={() => {
            setIsDocModalOpen(false);
            setTabData((prev) => ({ ...prev, documents: undefined, x_rays: undefined }));
          }}
        />
      )}

      {/* Quick Appointment Creation Modal */}
      {isAppModalOpen && (
        <DoctorQuickAppointmentModal
          isOpen={isAppModalOpen}
          onClose={() => setIsAppModalOpen(false)}
          onSuccess={() => {
            setIsAppModalOpen(false);
            doctorPatientsApi.getPatientOverview(idNum).then((data) => setOverview(data));
          }}
        />
      )}

      {/* Clinical Workspace & Full Authority Odontogram Modal */}
      {isClinicalModalOpen && overview && (
        <ClinicalWorkspaceModal
          patient={{ id: overview.id, first_name: overview.first_name, last_name: overview.last_name } as any}
          isOpen={isClinicalModalOpen}
          onClose={() => setIsClinicalModalOpen(false)}
        />
      )}
    </div>
  );
};


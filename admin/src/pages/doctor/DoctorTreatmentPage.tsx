import React, { useState, useEffect } from 'react';
import {
  Armchair,
  Clock,
  CheckCircle2,
  Activity,
  AlertTriangle,
  Play,
  RotateCw,
} from 'lucide-react';
import { getDoctorAppointments, updateDoctorAppointmentStatus } from '../../lib/api/doctorPortalApi';
import { doctorPatientsApi } from '../../lib/api/doctorPatientsApi';
import { Appointment, PatientOverview } from '../../types';
import { DoctorPatientOdontogramTab } from '../../features/doctor/workspaceTabs/DoctorPatientOdontogramTab';
import { DoctorPatientPrescriptionsTab } from '../../features/doctor/workspaceTabs/DoctorPatientPrescriptionsTab';
import { DoctorPatientInstructionsTab } from '../../features/doctor/workspaceTabs/DoctorPatientInstructionsTab';
import { PatientIntakeSummary } from '../../components/intake/PatientIntakeSummary';
import { ClinicalWorkspaceModal } from '../../features/patients/ClinicalWorkspaceModal';
import { Badge } from '../../components/ui/Badge';
import { Button } from '../../components/ui/Button';

type EmbeddedTab =
  | 'odontogram'
  | 'treatment_plans'
  | 'clinical_history'
  | 'intake'
  | 'prescriptions'
  | 'instructions'
  | 'documents';

export const DoctorTreatmentPage: React.FC = () => {
  const [appointments, setAppointments] = useState<Appointment[]>([]);
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [actionLoadingId, setActionLoadingId] = useState<number | null>(null);

  // Active selected patient for embedded clinical workspace
  const [selectedAppointment, setSelectedAppointment] = useState<Appointment | null>(null);
  const [selectedPatientOverview, setSelectedPatientOverview] = useState<PatientOverview | null>(null);

  // Embedded Tab State
  const [activeTab, setActiveTab] = useState<EmbeddedTab>('odontogram');

  // Modal mode fallback
  const [isModalOpen, setIsModalOpen] = useState<boolean>(false);

  // Tab Data Lazy Loading
  const [tabData, setTabData] = useState<Record<string, any>>({});
  const [tabLoading, setTabLoading] = useState<boolean>(false);

  // Fetch today's appointments
  const fetchAppointments = async () => {
    setIsLoading(true);
    try {
      const todayStr = new Date().toISOString().split('T')[0];
      const data = await getDoctorAppointments({ date: todayStr });
      setAppointments(data);

      // Auto-select first in-treatment appointment or first appointment
      const activeApp = data.find((a) => (a.status as string) === 'IN_TREATMENT') || data[0] || null;
      if (activeApp && (!selectedAppointment || !data.some((a) => a.id === selectedAppointment.id))) {
        handleSelectAppointment(activeApp);
      }
    } catch {
      // Ignore initial load error silently
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchAppointments();
  }, []);

  const handleSelectAppointment = async (app: Appointment) => {
    setSelectedAppointment(app);
    if (app.patient_id) {
      try {
        const overview = await doctorPatientsApi.getPatientOverview(app.patient_id);
        setSelectedPatientOverview(overview);
      } catch {
        setSelectedPatientOverview(null);
      }
    }
  };

  // Status transition helper (e.g. IN_TREATMENT, COMPLETED)
  const handleStatusChange = async (appId: number, newStatus: string) => {
    setActionLoadingId(appId);
    try {
      await updateDoctorAppointmentStatus(appId, { status: newStatus });
      await fetchAppointments();
    } catch (err: any) {
      alert(err.response?.data?.detail || 'Randevu durumu güncellenemedi.');
    } finally {
      setActionLoadingId(null);
    }
  };

  // Lazy load embedded tab data
  useEffect(() => {
    if (!selectedAppointment || !selectedAppointment.patient_id) return;
    const pId = selectedAppointment.patient_id;

    if (activeTab === 'odontogram' || activeTab === 'prescriptions' || activeTab === 'instructions') {
      return;
    }

    if (tabData[`${pId}_${activeTab}`]) return;

    setTabLoading(true);
    let promise: Promise<any> | null = null;

    switch (activeTab) {
      case 'treatment_plans':
        promise = doctorPatientsApi.getPatientTreatmentPlans(pId);
        break;
      case 'clinical_history':
        promise = doctorPatientsApi.getPatientClinicalHistory(pId);
        break;
      case 'intake':
        promise = doctorPatientsApi.getPatientIntake(pId);
        break;
      case 'documents':
        promise = doctorPatientsApi.getPatientDocuments(pId);
        break;
    }

    if (promise) {
      promise
        .then((res) => setTabData((prev) => ({ ...prev, [`${pId}_${activeTab}`]: res })))
        .catch(() => {})
        .finally(() => setTabLoading(false));
    } else {
      setTabLoading(false);
    }
  }, [activeTab, selectedAppointment]);

  const inTreatmentApps = appointments.filter((a) => (a.status as string) === 'IN_TREATMENT');
  const waitingApps = appointments.filter((a) => ['WAITING', 'ARRIVED', 'CONFIRMED'].includes(a.status as string));
  const completedApps = appointments.filter((a) => (a.status as string) === 'COMPLETED');

  const selectedPatientId = selectedAppointment?.patient_id || 0;

  return (
    <div className="p-6 max-w-7xl mx-auto space-y-6">
      {/* Top Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 bg-white p-5 rounded-2xl border border-gray-200 shadow-xs">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 flex items-center gap-2.5">
            <Armchair className="w-7 h-7 text-emerald-600" />
            <span>Tedavi Operasyonları & Koltuktaki Hastalarım</span>
          </h1>
          <p className="text-xs text-gray-500 mt-1">
            Koltuktaki hastalarınızın tedavi sürecini yönetin, odontogram diş şemasına bulgu işleyin ve klinik dosyayı canlı takip edin.
          </p>
        </div>

        <div className="flex items-center gap-2">
          <Button onClick={fetchAppointments} variant="outline" size="sm">
            <RotateCw className="w-4 h-4 mr-1.5" /> Yenile
          </Button>
          {selectedAppointment && (
            <Button
              onClick={() => setIsModalOpen(true)}
              className="bg-blue-600 hover:bg-blue-700 text-white font-semibold text-xs"
              size="sm"
            >
              <Activity className="w-4 h-4 mr-1.5" /> Tam Ekran Modal Aç
            </Button>
          )}
        </div>
      </div>

      {/* Chairside Summary KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <div className="bg-emerald-50 border border-emerald-200 rounded-xl p-4 flex items-center justify-between">
          <div>
            <div className="text-xs font-semibold text-emerald-800 uppercase tracking-wider">Koltuktaki Hastalar (İşlemde)</div>
            <div className="text-2xl font-bold text-emerald-950 mt-1">{inTreatmentApps.length}</div>
          </div>
          <div className="p-3 bg-emerald-600 text-white rounded-xl">
            <Armchair className="w-6 h-6" />
          </div>
        </div>

        <div className="bg-amber-50 border border-amber-200 rounded-xl p-4 flex items-center justify-between">
          <div>
            <div className="text-xs font-semibold text-amber-800 uppercase tracking-wider">Bekleyen / Sıradaki</div>
            <div className="text-2xl font-bold text-amber-950 mt-1">{waitingApps.length}</div>
          </div>
          <div className="p-3 bg-amber-500 text-white rounded-xl">
            <Clock className="w-6 h-6" />
          </div>
        </div>

        <div className="bg-sky-50 border border-sky-200 rounded-xl p-4 flex items-center justify-between">
          <div>
            <div className="text-xs font-semibold text-sky-800 uppercase tracking-wider">Tamamlanan Tedaviler</div>
            <div className="text-2xl font-bold text-sky-950 mt-1">{completedApps.length}</div>
          </div>
          <div className="p-3 bg-sky-600 text-white rounded-xl">
            <CheckCircle2 className="w-6 h-6" />
          </div>
        </div>
      </div>

      {/* In-Treatment & Waiting Patient Selector Section */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Active Chairs (IN_TREATMENT) */}
        <div className="bg-white p-5 rounded-2xl border border-gray-200 shadow-xs space-y-4">
          <div className="flex items-center justify-between border-b pb-3">
            <h2 className="text-base font-bold text-gray-900 flex items-center gap-2">
              <span className="w-3 h-3 rounded-full bg-emerald-500 animate-pulse"></span>
              Koltuktaki / Tedavideki Hastalar
            </h2>
            <Badge variant="success">{inTreatmentApps.length} Aktif Koltuk</Badge>
          </div>

          {isLoading ? (
            <div className="p-8 text-center text-xs text-gray-400">Yükleniyor...</div>
          ) : inTreatmentApps.length === 0 ? (
            <div className="p-8 text-center text-xs text-gray-400 bg-gray-50 rounded-xl border border-dashed border-gray-200">
              Şu anda koltukta aktif tedavisi süren hasta bulunmuyor.
            </div>
          ) : (
            <div className="space-y-3">
              {inTreatmentApps.map((app) => {
                const isSelected = selectedAppointment?.id === app.id;
                return (
                  <div
                    key={app.id}
                    className={`p-4 rounded-xl border transition-all cursor-pointer space-y-3 ${
                      isSelected
                        ? 'bg-emerald-50/80 border-emerald-400 ring-2 ring-emerald-500/20'
                        : 'bg-white border-gray-200 hover:border-emerald-300 hover:bg-gray-50'
                    }`}
                    onClick={() => handleSelectAppointment(app)}
                  >
                    <div className="flex items-center justify-between">
                      <div className="font-bold text-gray-900 text-sm">
                        {app.patient ? `${app.patient.first_name} ${app.patient.last_name}` : `Hasta #${app.patient_id}`}
                      </div>
                      <Badge variant="success">İşlemde / Koltukta</Badge>
                    </div>

                    <div className="text-xs text-gray-600 space-y-1">
                      <div>Hizmet: <span className="font-medium text-gray-900">{app.service?.name || '-'}</span></div>
                      <div>Oda/Koltuk: <span className="font-medium text-emerald-800">{(app as any).room_name || 'Varsayılan Koltuk'}</span></div>
                    </div>

                    <div className="flex flex-wrap items-center justify-between pt-2 border-t border-black/5 gap-2">
                      <Button
                        size="sm"
                        onClick={(e) => {
                          e.stopPropagation();
                          handleSelectAppointment(app);
                        }}
                        className={isSelected ? 'bg-emerald-700 text-white' : 'bg-emerald-600 text-white'}
                      >
                        <Activity className="w-3.5 h-3.5 mr-1" />
                        {isSelected ? 'Seçili (Sayfada Açık)' : 'Klinik Dosyayı Aç'}
                      </Button>

                      <Button
                        size="sm"
                        variant="outline"
                        disabled={actionLoadingId === app.id}
                        onClick={(e) => {
                          e.stopPropagation();
                          handleStatusChange(app.id, 'COMPLETED');
                        }}
                        className="text-emerald-700 border-emerald-300 hover:bg-emerald-100"
                      >
                        <CheckCircle2 className="w-3.5 h-3.5 mr-1" /> Tedaviyi Tamamla
                      </Button>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>

        {/* Waiting / Arrived Patients */}
        <div className="bg-white p-5 rounded-2xl border border-gray-200 shadow-xs space-y-4">
          <div className="flex items-center justify-between border-b pb-3">
            <h2 className="text-base font-bold text-gray-900 flex items-center gap-2">
              <Clock className="w-4 h-4 text-amber-500" />
              Bekleme Odasında & Sıradakiler
            </h2>
            <Badge variant="warning">{waitingApps.length} Bekliyor</Badge>
          </div>

          {isLoading ? (
            <div className="p-8 text-center text-xs text-gray-400">Yükleniyor...</div>
          ) : waitingApps.length === 0 ? (
            <div className="p-8 text-center text-xs text-gray-400 bg-gray-50 rounded-xl border border-dashed border-gray-200">
              Sırada bekleyen hasta bulunmuyor.
            </div>
          ) : (
            <div className="space-y-3 max-h-[360px] overflow-y-auto pr-1">
              {waitingApps.map((app) => (
                <div
                  key={app.id}
                  className="p-3.5 rounded-xl border border-gray-200 bg-white hover:border-amber-300 transition-all flex items-center justify-between gap-3"
                >
                  <div className="space-y-1">
                    <div className="font-bold text-gray-900 text-xs">
                      {app.patient ? `${app.patient.first_name} ${app.patient.last_name}` : `Hasta #${app.patient_id}`}
                    </div>
                    <div className="text-[11px] text-gray-500">
                      {app.service?.name} • {new Date(app.start_datetime).toLocaleTimeString('tr-TR', { hour: '2-digit', minute: '2-digit' })}
                    </div>
                  </div>

                  <div className="flex items-center gap-2">
                    <Button
                      size="sm"
                      disabled={actionLoadingId === app.id}
                      onClick={() => {
                        handleStatusChange(app.id, 'IN_TREATMENT');
                        handleSelectAppointment(app);
                      }}
                      className="bg-amber-600 hover:bg-amber-700 text-white text-xs px-2.5 py-1"
                    >
                      <Play className="w-3 h-3 mr-1" /> Koltuğa / Tedaviye Al
                    </Button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* Main Full Embedded Clinical Workspace Container */}
      {selectedAppointment && selectedPatientId > 0 && (
        <div className="bg-white rounded-2xl border border-gray-200 shadow-md p-6 space-y-6">
          {/* Patient Header Banner */}
          <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-gray-200 pb-5">
            <div className="space-y-1">
              <div className="flex items-center gap-3">
                <h2 className="text-xl font-bold text-gray-900">
                  {selectedPatientOverview
                    ? `${selectedPatientOverview.first_name} ${selectedPatientOverview.last_name}`
                    : selectedAppointment.patient
                    ? `${selectedAppointment.patient.first_name} ${selectedAppointment.patient.last_name}`
                    : `Hasta #${selectedPatientId}`}
                </h2>
                <Badge variant="info">Seçili Tedavi Koltuğu</Badge>
              </div>
              <p className="text-xs text-gray-500 flex flex-wrap items-center gap-3">
                <span>Telefon: {selectedPatientOverview?.phone || selectedAppointment.patient?.phone || '-'}</span>
                <span>• Randevu: {new Date(selectedAppointment.start_datetime).toLocaleString('tr-TR')}</span>
                <span>• Hizmet: {selectedAppointment.service?.name || '-'}</span>
              </p>
            </div>

            {/* Medical Warnings Alert */}
            {selectedPatientOverview?.medical_warnings && selectedPatientOverview.medical_warnings.length > 0 && (
              <div className="p-3 bg-amber-50 border border-amber-300 rounded-xl flex items-center gap-2 text-amber-900 text-xs font-semibold">
                <AlertTriangle className="w-4 h-4 text-amber-600 shrink-0" />
                <span>Risk: {selectedPatientOverview.medical_warnings.join(', ')}</span>
              </div>
            )}
          </div>

          {/* Embedded Workspace Navigation Tabs */}
          <div className="flex flex-wrap items-center gap-2 border-b border-gray-200 pb-3 text-xs">
            <button
              onClick={() => setActiveTab('odontogram')}
              className={`px-3.5 py-2 rounded-lg font-bold transition-all ${
                activeTab === 'odontogram'
                  ? 'bg-emerald-600 text-white shadow-xs'
                  : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
              }`}
            >
              Odontogram & Diş Bulguları
            </button>

            <button
              onClick={() => setActiveTab('treatment_plans')}
              className={`px-3.5 py-2 rounded-lg font-bold transition-all ${
                activeTab === 'treatment_plans'
                  ? 'bg-emerald-600 text-white shadow-xs'
                  : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
              }`}
            >
              Tedavi Planları
            </button>

            <button
              onClick={() => setActiveTab('clinical_history')}
              className={`px-3.5 py-2 rounded-lg font-bold transition-all ${
                activeTab === 'clinical_history'
                  ? 'bg-emerald-600 text-white shadow-xs'
                  : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
              }`}
            >
              Uygulanan Prosedürler & Notlar
            </button>

            <button
              onClick={() => setActiveTab('intake')}
              className={`px-3.5 py-2 rounded-lg font-bold transition-all ${
                activeTab === 'intake'
                  ? 'bg-emerald-600 text-white shadow-xs'
                  : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
              }`}
            >
              Tıbbi Anamnez & Riskler
            </button>

            <button
              onClick={() => setActiveTab('prescriptions')}
              className={`px-3.5 py-2 rounded-lg font-bold transition-all ${
                activeTab === 'prescriptions'
                  ? 'bg-emerald-600 text-white shadow-xs'
                  : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
              }`}
            >
              Reçeteler
            </button>

            <button
              onClick={() => setActiveTab('instructions')}
              className={`px-3.5 py-2 rounded-lg font-bold transition-all ${
                activeTab === 'instructions'
                  ? 'bg-emerald-600 text-white shadow-xs'
                  : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
              }`}
            >
              Bakım Talimatları
            </button>
          </div>

          {/* Embedded Workspace Content Panel */}
          <div className="min-h-[400px]">
            {activeTab === 'odontogram' && (
              <DoctorPatientOdontogramTab patientId={selectedPatientId} />
            )}

            {activeTab === 'prescriptions' && (
              <DoctorPatientPrescriptionsTab patientId={selectedPatientId} />
            )}

            {activeTab === 'instructions' && (
              <DoctorPatientInstructionsTab patientId={selectedPatientId} />
            )}

            {activeTab === 'intake' && (
              <div className="space-y-4">
                <h3 className="font-bold text-gray-900 text-sm">Hasta Anamnez Formu & Medikal Geçmiş</h3>
                <PatientIntakeSummary
                  intake={tabData[`${selectedPatientId}_intake`]?.intake || tabData[`${selectedPatientId}_intake`]}
                  warnings={tabData[`${selectedPatientId}_intake`]?.warnings}
                />
              </div>
            )}

            {activeTab === 'treatment_plans' && (
              <div className="space-y-4 text-xs">
                <div className="flex items-center justify-between border-b pb-2">
                  <h3 className="font-bold text-gray-900 text-sm">Tedavi Planları</h3>
                </div>
                {tabLoading ? (
                  <div className="p-8 text-center text-xs text-gray-400">Planlar yükleniyor...</div>
                ) : !tabData[`${selectedPatientId}_treatment_plans`] || tabData[`${selectedPatientId}_treatment_plans`].length === 0 ? (
                  <div className="p-8 text-center text-gray-400 bg-gray-50 rounded-xl border border-dashed border-gray-200">
                    Kayıtlı tedavi planı bulunmuyor. Detaylı plan eklemek için yukarıdaki "Tam Ekran Modal Aç" butonunu kullanabilirsiniz.
                  </div>
                ) : (
                  <div className="space-y-3">
                    {tabData[`${selectedPatientId}_treatment_plans`].map((plan: any) => (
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

            {activeTab === 'clinical_history' && (
              <div className="space-y-4 text-xs">
                <h3 className="font-bold text-gray-900 text-sm border-b pb-2">Uygulanan Prosedürler & Klinik Not Geçmişi</h3>
                {tabLoading ? (
                  <div className="p-8 text-center text-xs text-gray-400">Klinik geçmiş yükleniyor...</div>
                ) : !tabData[`${selectedPatientId}_clinical_history`] ? (
                  <div className="p-8 text-center text-gray-400 bg-gray-50 rounded-xl border border-dashed border-gray-200">
                    Kayıtlı klinik not veya işlem bulunmuyor.
                  </div>
                ) : (
                  <div className="space-y-3">
                    {tabData[`${selectedPatientId}_clinical_history`].notes?.map((n: any) => (
                      <div key={n.id} className="p-3 bg-sky-50/50 border border-sky-100 rounded-xl space-y-1">
                        <div className="flex justify-between font-bold text-sky-900">
                          <span>Klinik Notu</span>
                          <span className="text-[11px] text-gray-500">{new Date(n.created_at).toLocaleString('tr-TR')}</span>
                        </div>
                        <p className="text-gray-800">{n.content}</p>
                      </div>
                    ))}
                    {tabData[`${selectedPatientId}_clinical_history`].procedures?.map((proc: any) => (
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
          </div>
        </div>
      )}

      {/* Full Screen Modal Fallback */}
      {selectedAppointment && isModalOpen && (
        <ClinicalWorkspaceModal
          patient={
            selectedPatientOverview
              ? ({ id: selectedPatientOverview.id, first_name: selectedPatientOverview.first_name, last_name: selectedPatientOverview.last_name } as any)
              : ({ id: selectedPatientId, first_name: 'Hasta', last_name: `#${selectedPatientId}` } as any)
          }
          isOpen={isModalOpen}
          onClose={() => {
            setIsModalOpen(false);
            fetchAppointments();
          }}
        />
      )}
    </div>
  );
};

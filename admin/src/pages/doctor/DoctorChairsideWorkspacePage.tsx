import React, { useState, useEffect } from 'react';
import {
  Armchair,
  CheckCircle2,
  Activity,
  AlertTriangle,
  Play,
  RotateCw,
  Package,
  Wrench,
  Pill,
  FileCheck,
} from 'lucide-react';
import { getDoctorAppointments, updateDoctorAppointmentStatus } from '../../lib/api/doctorPortalApi';
import { doctorPatientsApi } from '../../lib/api/doctorPatientsApi';
import { Appointment, PatientOverview } from '../../types';
import { DoctorPatientOdontogramTab } from '../../features/doctor/workspaceTabs/DoctorPatientOdontogramTab';
import { DoctorPatientPrescriptionsTab } from '../../features/doctor/workspaceTabs/DoctorPatientPrescriptionsTab';
import { DoctorPatientInstructionsTab } from '../../features/doctor/workspaceTabs/DoctorPatientInstructionsTab';
import { PatientIntakeSummary } from '../../components/intake/PatientIntakeSummary';
import { DoctorMaterialUsageModal } from '../../features/doctor/DoctorMaterialUsageModal';
import { DoctorLabJobModal } from '../../features/doctor/DoctorLabJobModal';
import { Badge } from '../../components/ui/Badge';
import { Button } from '../../components/ui/Button';

type ChairsideTab =
  | 'odontogram'
  | 'treatment_plans'
  | 'procedures_notes'
  | 'materials_lab'
  | 'intake_risks'
  | 'prescriptions'
  | 'instructions';

export const DoctorChairsideWorkspacePage: React.FC = () => {
  const [appointments, setAppointments] = useState<Appointment[]>([]);
  const [actionLoadingId, setActionLoadingId] = useState<number | null>(null);

  // Active chairside appointment & patient
  const [selectedAppointment, setSelectedAppointment] = useState<Appointment | null>(null);
  const [selectedPatientOverview, setSelectedPatientOverview] = useState<PatientOverview | null>(null);

  // Active Embedded Tab
  const [activeTab, setActiveTab] = useState<ChairsideTab>('odontogram');

  // Quick Action Modals
  const [isMaterialModalOpen, setIsMaterialModalOpen] = useState<boolean>(false);
  const [isLabModalOpen, setIsLabModalOpen] = useState<boolean>(false);

  // Lazy tab data
  const [tabData, setTabData] = useState<Record<string, any>>({});
  const [tabLoading, setTabLoading] = useState<boolean>(false);

  // Fetch today's doctor appointments
  const fetchAppointments = async () => {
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
      // Ignore initial error silently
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

  // Lazy load tab data
  const fetchTabData = async () => {
    if (!selectedAppointment || !selectedAppointment.patient_id) return;
    const pId = selectedAppointment.patient_id;

    if (activeTab === 'odontogram' || activeTab === 'prescriptions' || activeTab === 'instructions') {
      return;
    }

    setTabLoading(true);
    let promise: Promise<any> | null = null;

    switch (activeTab) {
      case 'treatment_plans':
        promise = doctorPatientsApi.getPatientTreatmentPlans(pId);
        break;
      case 'procedures_notes':
        promise = doctorPatientsApi.getPatientClinicalHistory(pId);
        break;
      case 'intake_risks':
        promise = doctorPatientsApi.getPatientIntake(pId);
        break;
      case 'materials_lab':
        promise = Promise.all([
          doctorPatientsApi.getPatientClinicalHistory(pId).catch(() => null),
          doctorPatientsApi.getPatientOverview(pId).catch(() => null),
        ]);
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
  };

  useEffect(() => {
    fetchTabData();
  }, [activeTab, selectedAppointment]);

  const inTreatmentApps = appointments.filter((a) => (a.status as string) === 'IN_TREATMENT');
  const waitingApps = appointments.filter((a) => ['WAITING', 'ARRIVED', 'CONFIRMED'].includes(a.status as string));
  const selectedPatientId = selectedAppointment?.patient_id || 0;
  const selectedPatientName = selectedPatientOverview
    ? `${selectedPatientOverview.first_name} ${selectedPatientOverview.last_name}`
    : selectedAppointment?.patient
    ? `${selectedAppointment.patient.first_name} ${selectedAppointment.patient.last_name}`
    : `Hasta #${selectedPatientId}`;

  return (
    <div className="p-6 max-w-7xl mx-auto space-y-6">
      {/* Page Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 bg-white p-5 rounded-2xl border border-gray-200 shadow-xs">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 flex items-center gap-2.5">
            <Activity className="w-7 h-7 text-emerald-600" />
            <span>Canlı Operasyon Odası & Koltuk Başı Klinik Çalışma Alanı</span>
          </h1>
          <p className="text-xs text-gray-500 mt-1">
            Sayfadan ayrılmadan malzemelerinizi stoktan düşün, laboratuvara sipariş gönderin, diş bulgusu işleyin ve tüm operasyonel işlemleri tek seferde tamamlayın.
          </p>
        </div>

        <div className="flex items-center gap-2">
          <Button onClick={fetchAppointments} variant="outline" size="sm">
            <RotateCw className="w-4 h-4 mr-1.5" /> Canlı Veriyi Yenile
          </Button>
        </div>
      </div>

      {/* Quick In-Treatment Patient Switcher Ribbon */}
      <div className="bg-white p-4 rounded-2xl border border-gray-200 shadow-xs space-y-3">
        <div className="flex items-center justify-between">
          <span className="text-xs font-bold text-gray-700 uppercase tracking-wider flex items-center gap-2">
            <span className="w-2.5 h-2.5 rounded-full bg-emerald-500 animate-ping"></span>
            Koltuktaki Aktif Hastalarınız ({inTreatmentApps.length})
          </span>
          {waitingApps.length > 0 && (
            <span className="text-xs text-amber-700 font-semibold">Sırada Bekleyen: {waitingApps.length} Hasta</span>
          )}
        </div>

        <div className="flex flex-wrap items-center gap-3">
          {inTreatmentApps.length === 0 ? (
            <div className="text-xs text-gray-400 py-2">
              Şu anda koltukta aktif tedavisi süren hasta bulunmuyor. Aşağıdaki bekleme listesinden bir hastayı koltuğa alabilirsiniz.
            </div>
          ) : (
            inTreatmentApps.map((app) => {
              const isSelected = selectedAppointment?.id === app.id;
              return (
                <button
                  key={app.id}
                  onClick={() => handleSelectAppointment(app)}
                  className={`flex items-center gap-3 px-4 py-2.5 rounded-xl border text-xs font-bold transition-all ${
                    isSelected
                      ? 'bg-emerald-600 text-white border-emerald-600 shadow-sm ring-2 ring-emerald-500/30'
                      : 'bg-emerald-50 text-emerald-900 border-emerald-200 hover:bg-emerald-100'
                  }`}
                >
                  <Armchair className="w-4 h-4" />
                  <span>
                    {app.patient ? `${app.patient.first_name} ${app.patient.last_name}` : `Hasta #${app.patient_id}`}
                  </span>
                  <span className="opacity-75 font-normal">({(app as any).room_name || 'Koltuk'})</span>
                </button>
              );
            })
          )}

          {waitingApps.length > 0 && (
            <div className="flex items-center gap-2 ml-auto">
              <span className="text-xs text-gray-400">Sıradakiler:</span>
              {waitingApps.slice(0, 3).map((app) => (
                <button
                  key={app.id}
                  onClick={() => {
                    handleStatusChange(app.id, 'IN_TREATMENT');
                    handleSelectAppointment(app);
                  }}
                  className="px-3 py-1.5 bg-amber-50 hover:bg-amber-100 border border-amber-200 text-amber-900 rounded-lg text-xs font-medium transition-colors flex items-center gap-1.5"
                >
                  <Play className="w-3 h-3 text-amber-600" />
                  <span>{app.patient?.first_name}</span>
                </button>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* Main Single-Screen Clinical Workspace Container */}
      {selectedAppointment && selectedPatientId > 0 ? (
        <div className="bg-white rounded-2xl border border-gray-200 shadow-md p-6 space-y-6">
          {/* Patient Details & Single-Click Action Toolbar */}
          <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4 border-b border-gray-200 pb-5">
            <div className="space-y-1">
              <div className="flex items-center gap-3">
                <h2 className="text-xl font-bold text-gray-900">{selectedPatientName}</h2>
                <Badge variant="success">Koltukta / İşlemde</Badge>
              </div>
              <p className="text-xs text-gray-500 flex flex-wrap items-center gap-3">
                <span>Telefon: {selectedPatientOverview?.phone || selectedAppointment.patient?.phone || '-'}</span>
                <span>• Hizmet: {selectedAppointment.service?.name || '-'}</span>
                <span>• Oda/Koltuk: {(selectedAppointment as any).room_name || 'Koltuk 1'}</span>
              </p>
            </div>

            {/* Medical Warnings Alert Box */}
            {selectedPatientOverview?.medical_warnings && selectedPatientOverview.medical_warnings.length > 0 && (
              <div className="p-3 bg-amber-50 border border-amber-300 rounded-xl flex items-center gap-2 text-amber-900 text-xs font-semibold">
                <AlertTriangle className="w-4 h-4 text-amber-600 shrink-0" />
                <span>Medikal Risk / Alerji: {selectedPatientOverview.medical_warnings.join(', ')}</span>
              </div>
            )}

            {/* Single-Click All-in-One Action Toolbar */}
            <div className="flex flex-wrap items-center gap-2">
              <Button
                onClick={() => setIsMaterialModalOpen(true)}
                className="bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-semibold shadow-xs"
                size="sm"
              >
                <Package className="w-4 h-4 mr-1.5" /> Malzeme Kullan (Stok Düş)
              </Button>

              <Button
                onClick={() => setIsLabModalOpen(true)}
                className="bg-purple-600 hover:bg-purple-700 text-white text-xs font-semibold shadow-xs"
                size="sm"
              >
                <Wrench className="w-4 h-4 mr-1.5" /> Laboratuvara Gönder
              </Button>

              <Button
                onClick={() => setActiveTab('prescriptions')}
                className="bg-sky-600 hover:bg-sky-700 text-white text-xs font-semibold shadow-xs"
                size="sm"
              >
                <Pill className="w-4 h-4 mr-1.5" /> Reçete Yaz
              </Button>

              <Button
                onClick={() => setActiveTab('instructions')}
                className="bg-teal-600 hover:bg-teal-700 text-white text-xs font-semibold shadow-xs"
                size="sm"
              >
                <FileCheck className="w-4 h-4 mr-1.5" /> Bakım Talimatı
              </Button>

              <Button
                disabled={actionLoadingId === selectedAppointment.id}
                onClick={() => handleStatusChange(selectedAppointment.id, 'COMPLETED')}
                className="bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-bold shadow-sm"
                size="sm"
              >
                <CheckCircle2 className="w-4 h-4 mr-1.5" /> Tedaviyi Tamamla
              </Button>
            </div>
          </div>

          {/* Embedded Operasyon Workspace Tabs */}
          <div className="flex flex-wrap items-center gap-2 border-b border-gray-200 pb-3 text-xs">
            <button
              onClick={() => setActiveTab('odontogram')}
              className={`px-4 py-2.5 rounded-xl font-bold transition-all ${
                activeTab === 'odontogram'
                  ? 'bg-emerald-600 text-white shadow-xs'
                  : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
              }`}
            >
              Odontogram & Diş Bulguları
            </button>

            <button
              onClick={() => setActiveTab('treatment_plans')}
              className={`px-4 py-2.5 rounded-xl font-bold transition-all ${
                activeTab === 'treatment_plans'
                  ? 'bg-emerald-600 text-white shadow-xs'
                  : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
              }`}
            >
              Tedavi Planları
            </button>

            <button
              onClick={() => setActiveTab('procedures_notes')}
              className={`px-4 py-2.5 rounded-xl font-bold transition-all ${
                activeTab === 'procedures_notes'
                  ? 'bg-emerald-600 text-white shadow-xs'
                  : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
              }`}
            >
              Uygulanan Prosedürler & Notlar
            </button>

            <button
              onClick={() => setActiveTab('materials_lab')}
              className={`px-4 py-2.5 rounded-xl font-bold transition-all ${
                activeTab === 'materials_lab'
                  ? 'bg-emerald-600 text-white shadow-xs'
                  : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
              }`}
            >
              Kullanılan Malzeme & Lab Geçmişi
            </button>

            <button
              onClick={() => setActiveTab('intake_risks')}
              className={`px-4 py-2.5 rounded-xl font-bold transition-all ${
                activeTab === 'intake_risks'
                  ? 'bg-emerald-600 text-white shadow-xs'
                  : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
              }`}
            >
              Tıbbi Anamnez & Riskler
            </button>

            <button
              onClick={() => setActiveTab('prescriptions')}
              className={`px-4 py-2.5 rounded-xl font-bold transition-all ${
                activeTab === 'prescriptions'
                  ? 'bg-emerald-600 text-white shadow-xs'
                  : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
              }`}
            >
              Reçeteler
            </button>

            <button
              onClick={() => setActiveTab('instructions')}
              className={`px-4 py-2.5 rounded-xl font-bold transition-all ${
                activeTab === 'instructions'
                  ? 'bg-emerald-600 text-white shadow-xs'
                  : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
              }`}
            >
              Bakım Talimatları
            </button>
          </div>

          {/* Embedded Content Panel */}
          <div className="min-h-[420px]">
            {activeTab === 'odontogram' && (
              <DoctorPatientOdontogramTab patientId={selectedPatientId} />
            )}

            {activeTab === 'prescriptions' && (
              <DoctorPatientPrescriptionsTab patientId={selectedPatientId} />
            )}

            {activeTab === 'instructions' && (
              <DoctorPatientInstructionsTab patientId={selectedPatientId} />
            )}

            {activeTab === 'intake_risks' && (
              <div className="space-y-4">
                <h3 className="font-bold text-gray-900 text-sm">Hasta Anamnez Formu & Tıbbi Risk Kayıtları</h3>
                {tabLoading ? (
                  <div className="p-8 text-center text-xs text-gray-400">Anamnez yükleniyor...</div>
                ) : (
                  <PatientIntakeSummary
                    intake={tabData[`${selectedPatientId}_intake_risks`]?.intake || tabData[`${selectedPatientId}_intake_risks`]}
                    warnings={tabData[`${selectedPatientId}_intake_risks`]?.warnings}
                  />
                )}
              </div>
            )}

            {activeTab === 'treatment_plans' && (
              <div className="space-y-4 text-xs">
                <h3 className="font-bold text-gray-900 text-sm border-b pb-2">Planlanan Tedaviler & Kalemler</h3>
                {tabLoading ? (
                  <div className="p-8 text-center text-xs text-gray-400">Planlar yükleniyor...</div>
                ) : !tabData[`${selectedPatientId}_treatment_plans`] || tabData[`${selectedPatientId}_treatment_plans`].length === 0 ? (
                  <div className="p-8 text-center text-gray-400 bg-gray-50 rounded-xl border border-dashed border-gray-200">
                    Kayıtlı tedavi planı bulunmuyor.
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

            {activeTab === 'procedures_notes' && (
              <div className="space-y-4 text-xs">
                <h3 className="font-bold text-gray-900 text-sm border-b pb-2">Uygulanan Prosedürler & Klinik Not Geçmişi</h3>
                {tabLoading ? (
                  <div className="p-8 text-center text-xs text-gray-400">Klinik geçmiş yükleniyor...</div>
                ) : !tabData[`${selectedPatientId}_procedures_notes`] ? (
                  <div className="p-8 text-center text-gray-400 bg-gray-50 rounded-xl border border-dashed border-gray-200">
                    Kayıtlı klinik not veya işlem bulunmuyor.
                  </div>
                ) : (
                  <div className="space-y-3">
                    {tabData[`${selectedPatientId}_procedures_notes`].notes?.map((n: any) => (
                      <div key={n.id} className="p-3 bg-sky-50/50 border border-sky-100 rounded-xl space-y-1">
                        <div className="flex justify-between font-bold text-sky-900">
                          <span>Klinik Notu</span>
                          <span className="text-[11px] text-gray-500">{new Date(n.created_at).toLocaleString('tr-TR')}</span>
                        </div>
                        <p className="text-gray-800">{n.content}</p>
                      </div>
                    ))}
                    {tabData[`${selectedPatientId}_procedures_notes`].procedures?.map((proc: any) => (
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

            {activeTab === 'materials_lab' && (
              <div className="space-y-4 text-xs">
                <h3 className="font-bold text-gray-900 text-sm border-b pb-2">Kullanılan Malzemeler & Dental Laboratuvar İşi Takibi</h3>
                <div className="p-4 bg-gray-50 border border-gray-200 rounded-xl space-y-2">
                  <p className="text-gray-700 font-semibold">Bu Hasta İçin Gerçekleştirilen Operasyonel İşlemler:</p>
                  <p className="text-gray-500 text-[11px]">
                    Yukarıdaki <span className="font-bold text-indigo-700">"Malzeme Kullan (Stok Düş)"</span> butonundan kullanılan kompozit, anestezi, sütür malzemeleri stoktan düşebilir; <span className="font-bold text-purple-700">"Laboratuvara Gönder"</span> butonundan zirkonyum / porselen siparişi oluşturabilirsiniz.
                  </p>
                </div>
              </div>
            )}
          </div>
        </div>
      ) : (
        <div className="p-12 text-center text-sm text-gray-500 bg-white rounded-2xl border border-gray-200 shadow-xs">
          Lütfen klinik dosyayı görüntülemek ve işlem yapmak için yukarıdaki listeden bir hasta seçiniz.
        </div>
      )}

      {/* Doctor Quick Action Modals */}
      {selectedAppointment && (
        <>
          <DoctorMaterialUsageModal
            isOpen={isMaterialModalOpen}
            onClose={() => setIsMaterialModalOpen(false)}
            patientId={selectedPatientId}
            patientName={selectedPatientName}
            onSuccess={() => {
              fetchTabData();
            }}
          />

          <DoctorLabJobModal
            isOpen={isLabModalOpen}
            onClose={() => setIsLabModalOpen(false)}
            patientId={selectedPatientId}
            patientName={selectedPatientName}
            onSuccess={() => {
              fetchTabData();
            }}
          />
        </>
      )}
    </div>
  );
};

import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Stethoscope,
  Clock,
  Play,
  CheckCircle2,
  AlertTriangle,
  RefreshCw,
  FolderOpen,
  Armchair,
  Package,
  Layers,
} from 'lucide-react';
import { phase15Api } from '../../lib/api/phase15Api';
import { DoctorTodayResponse } from '../../types/phase15';
import { Badge } from '../../components/ui/Badge';
import { DoctorMaterialUsageModal } from '../../components/doctor/DoctorMaterialUsageModal';
import { DoctorInstrumentSetModal } from '../../components/doctor/DoctorInstrumentSetModal';
import { DoctorGlobalTriageQueueCard } from '../../features/clinical-ai/DoctorGlobalTriageQueueCard';


export const DoctorTodayPage: React.FC = () => {
  const navigate = useNavigate();
  const [todayData, setTodayData] = useState<DoctorTodayResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [actionLoadingId, setActionLoadingId] = useState<number | null>(null);

  // Phase 16 Modals
  const [selectedMatApp, setSelectedMatApp] = useState<{ appointmentId: number; patientId: number } | null>(null);
  const [selectedSetApp, setSelectedSetApp] = useState<{ appointmentId: number; patientId: number } | null>(null);


  const fetchDoctorToday = async () => {
    setError(null);
    try {
      const data = await phase15Api.getDoctorToday();
      setTodayData(data);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Bugünkü hasta verileriniz yüklenemedi.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchDoctorToday();
  }, []);

  // 30 Seconds Polling
  useEffect(() => {
    const timer = setInterval(() => {
      fetchDoctorToday();
    }, 30000);
    return () => clearInterval(timer);
  }, []);

  const handleStartTreatment = async (id: number) => {
    setActionLoadingId(id);
    try {
      await phase15Api.doctorStartTreatment(id);
      await fetchDoctorToday();
    } catch (err: any) {
      alert(err.response?.data?.detail || 'Tedaviye başlama işlemi başarısız.');
    } finally {
      setActionLoadingId(null);
    }
  };

  const handleCompleteTreatment = async (id: number) => {
    setActionLoadingId(id);
    try {
      await phase15Api.doctorCompleteTreatment(id);
      await fetchDoctorToday();
    } catch (err: any) {
      alert(err.response?.data?.detail || 'Tedavi tamamlama işlemi başarısız.');
    } finally {
      setActionLoadingId(null);
    }
  };

  const handleOpenWorkspace = (patientId: number) => {
    navigate(`/doctor/workspace?patient_id=${patientId}`);
  };

  if (loading && !todayData) {
    return (
      <div className="flex items-center justify-center min-h-[400px]">
        <RefreshCw className="w-8 h-8 animate-spin text-blue-600" />
      </div>
    );
  }

  const nextApp = todayData?.next_appointment;

  return (
    <div className="space-y-6">
      {/* Title & Refresh */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 flex items-center gap-2">
            <Stethoscope className="w-7 h-7 text-blue-600" />
            Bugünkü Koltuk Başı Hastalarım
          </h1>
          <p className="text-gray-500 text-sm mt-1">
            Resepsiyondan gelen hastalarınızı görün, tedaviye başlayın ve klinik çalışma alanına tek tıkla geçin.
          </p>
        </div>

        <button
          onClick={() => fetchDoctorToday()}
          className="flex items-center gap-1.5 px-3.5 py-2 bg-white border border-gray-300 rounded-lg text-sm font-medium text-gray-700 hover:bg-gray-50 transition-colors shadow-sm"
        >
          <RefreshCw className="w-4 h-4 text-gray-500" /> Yenile
        </button>
      </div>

      {error && (
        <div className="p-4 bg-red-50 border border-red-200 rounded-lg text-red-700 text-sm">
          {error}
        </div>
      )}

      <DoctorGlobalTriageQueueCard />

      {/* Next Patient Highlight Card */}
      {nextApp && (
        <div className="bg-gradient-to-r from-blue-600 to-indigo-700 rounded-2xl p-6 text-white shadow-lg space-y-4">
          <div className="flex items-center justify-between">
            <span className="text-xs uppercase font-bold tracking-wider text-blue-100 bg-white/20 px-3 py-1 rounded-full">
              Sıradaki Hasta / Koltuğa Çağrılacak
            </span>
            <span className="text-sm font-medium text-blue-100">
              Randevu Saati: {new Date(nextApp.start_datetime).toLocaleTimeString('tr-TR', { hour: '2-digit', minute: '2-digit' })}
            </span>
          </div>

          <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
            <div>
              <h2 className="text-2xl font-extrabold">
                {nextApp.patient?.first_name} {nextApp.patient?.last_name}
              </h2>
              <div className="text-blue-100 text-sm mt-1">
                İşlem: <strong className="text-white">{nextApp.service?.name}</strong> | Tel: {nextApp.patient?.phone}
              </div>
              {nextApp.treatment_room && (
                <div className="text-xs text-blue-200 mt-1">
                  Atanan Koltuk: <strong className="text-white">{nextApp.treatment_room.name}</strong>
                </div>
              )}
            </div>

            <div className="flex flex-wrap items-center gap-3">
              {(nextApp.status === 'WAITING' || nextApp.status === 'ARRIVED') && (
                <button
                  onClick={() => handleStartTreatment(nextApp.id)}
                  disabled={actionLoadingId === nextApp.id}
                  className="px-5 py-2.5 bg-white text-blue-700 hover:bg-blue-50 rounded-xl font-bold text-sm flex items-center gap-2 shadow-md transition-transform active:scale-95"
                >
                  <Play className="w-4 h-4 fill-current" />
                  {actionLoadingId === nextApp.id ? 'Başlatılıyor...' : 'Tedaviye Başla'}
                </button>
              )}

              <button
                onClick={() => handleOpenWorkspace(nextApp.patient_id)}
                className="px-4 py-2.5 bg-white/10 hover:bg-white/20 text-white rounded-xl text-sm font-semibold flex items-center gap-2 border border-white/30"
              >
                <FolderOpen className="w-4 h-4" /> Klinik Çalışma Alanı
              </button>
            </div>
          </div>

          {nextApp.has_medical_warning && (
            <div className="p-3 bg-red-500/30 border border-red-300/40 rounded-xl text-xs font-semibold text-white flex items-center gap-2">
              <AlertTriangle className="w-4 h-4 flex-shrink-0" />
              <span>Tıbbi Uyarı: {nextApp.medical_warning_summary}</span>
            </div>
          )}
        </div>
      )}

      {/* Grid of Sections: In Treatment, Waiting, Completed */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Koltuktaki Hasta (Active IN_TREATMENT) */}
        <div className="bg-white p-5 rounded-xl border border-purple-200 shadow-sm space-y-4">
          <h3 className="font-bold text-purple-900 text-base flex items-center gap-2">
            <Armchair className="w-5 h-5 text-purple-600" />
            Koltuğumda (İşlemde)
          </h3>

          <div className="space-y-3">
            {todayData?.in_treatment_patients.map((app) => (
              <div key={app.id} className="p-4 bg-purple-50 rounded-xl border border-purple-200 space-y-3">
                <div className="flex items-start justify-between">
                  <div>
                    <div className="font-bold text-gray-900 text-base">
                      {app.patient?.first_name} {app.patient?.last_name}
                    </div>
                    <div className="text-xs text-purple-800 font-medium mt-0.5">
                      {app.service?.name}
                    </div>
                  </div>
                  <Badge variant="info">İşlemde</Badge>
                </div>

                <div className="flex flex-wrap items-center gap-1.5 pt-2 border-t border-purple-200">
                  <button
                    onClick={() => setSelectedMatApp({ appointmentId: app.id, patientId: app.patient_id })}
                    className="px-2.5 py-1.5 bg-sky-600 text-white rounded-lg text-xs font-semibold hover:bg-sky-700 flex items-center gap-1"
                  >
                    <Package className="w-3.5 h-3.5" /> Malzemeler
                  </button>
                  <button
                    onClick={() => setSelectedSetApp({ appointmentId: app.id, patientId: app.patient_id })}
                    className="px-2.5 py-1.5 bg-purple-700 text-white rounded-lg text-xs font-semibold hover:bg-purple-800 flex items-center gap-1"
                  >
                    <Layers className="w-3.5 h-3.5" /> Steril Set
                  </button>
                  <button
                    onClick={() => handleOpenWorkspace(app.patient_id)}
                    className="px-2.5 py-1.5 bg-gray-100 text-gray-700 rounded-lg text-xs font-semibold hover:bg-gray-200 flex items-center gap-1 ml-auto"
                  >
                    <FolderOpen className="w-3.5 h-3.5" /> Detay
                  </button>
                  <button
                    onClick={() => handleCompleteTreatment(app.id)}
                    disabled={actionLoadingId === app.id}
                    className="px-3 py-1.5 bg-green-600 text-white rounded-lg text-xs font-semibold hover:bg-green-700 flex items-center gap-1"
                  >
                    <CheckCircle2 className="w-3.5 h-3.5" /> Tamamla
                  </button>
                </div>
              </div>

            ))}

            {todayData?.in_treatment_patients.length === 0 && (
              <div className="text-center py-6 text-gray-400 text-sm">
                Şu an koltuğunuzda işlemde hasta bulunmuyor.
              </div>
            )}
          </div>
        </div>

        {/* Bekleyen Hastalar (WAITING & ARRIVED) */}
        <div className="bg-white p-5 rounded-xl border border-amber-200 shadow-sm space-y-4">
          <h3 className="font-bold text-amber-900 text-base flex items-center gap-2">
            <Clock className="w-5 h-5 text-amber-600" />
            Bekleyen Hastalarım ({todayData?.waiting_patients.length || 0})
          </h3>

          <div className="space-y-3 max-h-[500px] overflow-y-auto">
            {todayData?.waiting_patients.map((app) => (
              <div key={app.id} className="p-4 bg-amber-50/50 rounded-xl border border-amber-200 space-y-2">
                <div className="flex items-start justify-between">
                  <div>
                    <div className="font-bold text-gray-900 text-sm">
                      {app.patient?.first_name} {app.patient?.last_name}
                    </div>
                    <div className="text-xs text-gray-500">{app.service?.name}</div>
                  </div>
                  <Badge variant={app.status === 'WAITING' ? 'warning' : 'default'}>
                    {app.status === 'WAITING' ? 'Bekleme Odasında' : 'Geldi'}
                  </Badge>
                </div>

                <div className="flex items-center justify-between pt-2 border-t border-amber-100">
                  <button
                    onClick={() => handleStartTreatment(app.id)}
                    disabled={actionLoadingId === app.id}
                    className="px-3 py-1.5 bg-blue-600 text-white rounded text-xs font-semibold hover:bg-blue-700 flex items-center gap-1"
                  >
                    <Play className="w-3 h-3 fill-current" /> Tedaviye Başla
                  </button>
                  <button
                    onClick={() => handleOpenWorkspace(app.patient_id)}
                    className="text-xs text-blue-600 hover:underline font-medium"
                  >
                    Detay
                  </button>
                </div>
              </div>
            ))}

            {todayData?.waiting_patients.length === 0 && (
              <div className="text-center py-6 text-gray-400 text-sm">
                Bekleyen hasta kalmadı.
              </div>
            )}
          </div>
        </div>

        {/* Tamamlanan Hastalar (COMPLETED) */}
        <div className="bg-white p-5 rounded-xl border border-green-200 shadow-sm space-y-4">
          <h3 className="font-bold text-green-900 text-base flex items-center gap-2">
            <CheckCircle2 className="w-5 h-5 text-green-600" />
            Bugün Tamamlananlar ({todayData?.completed_patients.length || 0})
          </h3>

          <div className="space-y-3 max-h-[500px] overflow-y-auto">
            {todayData?.completed_patients.map((app) => (
              <div key={app.id} className="p-3.5 bg-green-50/50 rounded-xl border border-green-200 flex items-center justify-between">
                <div>
                  <div className="font-bold text-gray-900 text-sm">
                    {app.patient?.first_name} {app.patient?.last_name}
                  </div>
                  <div className="text-xs text-gray-500">{app.service?.name}</div>
                </div>
                <button
                  onClick={() => handleOpenWorkspace(app.patient_id)}
                  className="px-2.5 py-1 bg-white border border-green-300 text-green-800 rounded text-xs font-semibold hover:bg-green-100"
                >
                  Kayıtlar
                </button>
              </div>
            ))}

            {todayData?.completed_patients.length === 0 && (
              <div className="text-center py-6 text-gray-400 text-sm">
                Henüz bugün tamamlanmış hasta yok.
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Phase 16 Modals */}
      {selectedMatApp && (
        <DoctorMaterialUsageModal
          isOpen={!!selectedMatApp}
          appointmentId={selectedMatApp.appointmentId}
          patientId={selectedMatApp.patientId}
          onClose={() => setSelectedMatApp(null)}
          onSuccess={() => fetchDoctorToday()}
        />
      )}

      {selectedSetApp && (
        <DoctorInstrumentSetModal
          isOpen={!!selectedSetApp}
          appointmentId={selectedSetApp.appointmentId}
          patientId={selectedSetApp.patientId}
          onClose={() => setSelectedSetApp(null)}
          onSuccess={() => fetchDoctorToday()}
        />
      )}
    </div>
  );
};


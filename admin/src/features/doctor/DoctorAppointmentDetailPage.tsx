import React, { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import {
  Calendar,
  Clock,
  User,
  Phone,
  Mail,
  FileText,
  Activity,
  CheckCircle2,
  XCircle,
  AlertTriangle,
  ArrowLeft,
  PlusCircle,
  ShieldAlert,
  Upload,
  FileCheck,
  RotateCw,
} from 'lucide-react';
import { Card } from '../../components/ui/Card';
import { Button } from '../../components/ui/Button';
import { Badge } from '../../components/ui/Badge';
import { Spinner } from '../../components/ui/Spinner';
import { Modal } from '../../components/ui/Modal';
import { Input } from '../../components/ui/Input';
import { RescheduleModal } from './RescheduleModal';

import { DoctorIntakeViewModal } from './DoctorIntakeViewModal';
import { DoctorDocumentUploadModal } from './DoctorDocumentUploadModal';
import { DoctorAssignConsentModal } from './DoctorAssignConsentModal';
import { DoctorPatientTimelineTab } from './DoctorPatientTimelineTab';
import { ClinicalWorkspaceModal } from '../patients/ClinicalWorkspaceModal';

import { Appointment, PatientQuickView } from '../../types';
import {
  getDoctorAppointmentDetail,
  updateDoctorAppointmentStatus,
  addDoctorClinicalNote,
  recordDoctorProcedure,
  getPatientQuickView,
} from '../../lib/api/doctorPortalApi';

import { doctorPatientsApi } from '../../lib/api/doctorPatientsApi';

export const DoctorAppointmentDetailPage: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();

  const [appointment, setAppointment] = useState<Appointment | null>(null);
  const [patientSummary, setPatientSummary] = useState<PatientQuickView | null>(null);
  const [clinicalNotes, setClinicalNotes] = useState<any[]>([]);
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [isActionLoading, setIsActionLoading] = useState<boolean>(false);

  // Existing Modal states
  const [isRescheduleOpen, setIsRescheduleOpen] = useState<boolean>(false);
  const [isCancelModalOpen, setIsCancelModalOpen] = useState<boolean>(false);
  const [cancelReason, setCancelReason] = useState<string>('');
  const [isNoteModalOpen, setIsNoteModalOpen] = useState<boolean>(false);
  const [noteType, setNoteType] = useState<string>('GENERAL');
  const [noteContent, setNoteContent] = useState<string>('');
  const [isProcedureModalOpen, setIsProcedureModalOpen] = useState<boolean>(false);
  const [procedureName, setProcedureName] = useState<string>('');
  const [procedureNotes, setProcedureNotes] = useState<string>('');

  // Phase 13 Modal states
  const [isIntakeModalOpen, setIsIntakeModalOpen] = useState<boolean>(false);
  const [isDocumentUploadOpen, setIsDocumentUploadOpen] = useState<boolean>(false);
  const [isAssignConsentOpen, setIsAssignConsentOpen] = useState<boolean>(false);
  const [isClinicalWorkspaceOpen, setIsClinicalWorkspaceOpen] = useState<boolean>(false);
  const [activeTab, setActiveTab] = useState<'SUMMARY' | 'TIMELINE'>('SUMMARY');


  const appId = id ? parseInt(id, 10) : 0;

  const fetchDetail = async () => {
    if (!id || isNaN(appId) || appId <= 0) {
      setError('Geçersiz randevu numarası.');
      setIsLoading(false);
      return;
    }
    setIsLoading(true);
    setError(null);
    try {
      const appData = await getDoctorAppointmentDetail(appId);
      setAppointment(appData);

      if (appData?.patient_id) {
        const [pSummary, cHistory] = await Promise.all([
          getPatientQuickView(appData.patient_id).catch(() => null),
          doctorPatientsApi.getPatientClinicalHistory(appData.patient_id).catch(() => ({ notes: [], procedures: [] })),
        ]);
        setPatientSummary(pSummary);
        setClinicalNotes(cHistory?.notes || []);
      }
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Randevu detayı yüklenemedi.');
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchDetail();
  }, [id]);

  const handleStatusUpdate = async (status: string, reason?: string) => {
    if (!appointment) return;
    setIsActionLoading(true);
    try {
      const updated = await updateDoctorAppointmentStatus(appointment.id, { status, reason });
      setAppointment(updated);
      setIsCancelModalOpen(false);
      setCancelReason('');
    } catch (err: any) {
      alert(err.response?.data?.detail || 'Randevu durumu güncellenemedi.');
    } finally {
      setIsActionLoading(false);
    }
  };

  const handleAddNote = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!appointment || !noteContent.trim()) return;
    setIsActionLoading(true);
    try {
      await addDoctorClinicalNote(appointment.patient_id, {
        note_type: noteType,
        content: noteContent,
      });
      setNoteContent('');
      setIsNoteModalOpen(false);
      await fetchDetail();
    } catch (err: any) {
      alert(err.response?.data?.detail || 'Not eklenemedi.');
    } finally {
      setIsActionLoading(false);
    }
  };

  const handleRecordProcedure = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!appointment || !procedureName.trim()) return;
    setIsActionLoading(true);
    try {
      await recordDoctorProcedure(appointment.patient_id, {
        procedure_name: procedureName,
        appointment_id: appointment.id,
        notes: procedureNotes,
        performed_at: new Date().toISOString(),
      });
      setProcedureName('');
      setProcedureNotes('');
      setIsProcedureModalOpen(false);
      await fetchDetail();
    } catch (err: any) {
      alert(err.response?.data?.detail || 'İşlem kaydedilemedi.');
    } finally {
      setIsActionLoading(false);
    }
  };

  if (isLoading) {
    return (
      <div className="flex justify-center py-12">
        <Spinner size="lg" />
      </div>
    );
  }

  if (error || !appointment) {
    return (
      <div className="p-6 bg-red-50 border border-red-200 text-red-700 rounded-xl space-y-4 max-w-xl mx-auto shadow-xs">
        <p className="font-semibold">{error || 'Randevu bulunamadı.'}</p>
        <div className="flex items-center gap-2">
          <Button variant="outline" onClick={() => fetchDetail()}>
            <RotateCw className="w-4 h-4 mr-2" /> Tekrar Dene
          </Button>
          <Button variant="outline" onClick={() => navigate('/doctor/appointments')}>
            <ArrowLeft className="w-4 h-4 mr-2" /> Listeye Dön
          </Button>
        </div>
      </div>
    );
  }

  const formatDateTime = (iso: string) => {
    return new Date(iso).toLocaleString('tr-TR', {
      day: '2-digit',
      month: '2-digit',
      year: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    });
  };

  return (
    <div className="space-y-6">
      {/* Top Bar */}
      <div className="flex items-center justify-between">
        <Button variant="outline" onClick={() => navigate('/doctor/appointments')} size="sm">
          <ArrowLeft className="w-4 h-4 mr-1.5" /> Geri Dön
        </Button>
        <div className="flex items-center gap-2">
          <Button
            onClick={() => setIsClinicalWorkspaceOpen(true)}
            className="bg-blue-600 hover:bg-blue-700 text-white font-semibold text-xs"
            size="sm"
          >
            <Activity className="w-4 h-4 mr-1.5" /> Odontogram & Klinik Dosya (Bulgu/Tedavi)
          </Button>
          <Badge variant={appointment.status === 'CONFIRMED' ? 'info' : 'default'}>
            {appointment.status}
          </Badge>
        </div>
      </div>

      {/* Main Appointment Card */}
      <Card className="p-6 space-y-6">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b pb-6">
          <div className="space-y-1">
            <h1 className="text-2xl font-bold text-gray-900">
              {appointment.patient ? `${appointment.patient.first_name} ${appointment.patient.last_name}` : `Hasta #${appointment.patient_id}`}
            </h1>
            <div className="flex flex-wrap items-center gap-4 text-sm text-gray-600">
              <span className="flex items-center gap-1.5">
                <Calendar className="w-4 h-4 text-emerald-600" />
                {formatDateTime(appointment.start_datetime)}
              </span>
              <span className="flex items-center gap-1.5">
                <Clock className="w-4 h-4 text-emerald-600" />
                {appointment.service ? appointment.service.name : `Hizmet #${appointment.service_id}`}
              </span>
            </div>
          </div>

          {/* Action Buttons */}
          {appointment.status !== 'CANCELLED' && appointment.status !== 'COMPLETED' && (
            <div className="flex flex-wrap gap-2">
              <Button
                onClick={() => setIsClinicalWorkspaceOpen(true)}
                className="bg-blue-600 hover:bg-blue-700 text-white shadow-xs"
                size="sm"
              >
                <Activity className="w-4 h-4 mr-1.5" /> Odontogram & Bulgu/Tedavi Ekle
              </Button>

              <Button
                onClick={() => handleStatusUpdate('COMPLETED')}
                disabled={isActionLoading}
                className="bg-emerald-600 hover:bg-emerald-700 text-white"
                size="sm"
              >
                <CheckCircle2 className="w-4 h-4 mr-1.5" /> Tamamlandı
              </Button>


              <Button
                onClick={() => handleStatusUpdate('NO_SHOW')}
                disabled={isActionLoading}
                className="bg-amber-600 hover:bg-amber-700 text-white"
                size="sm"
              >
                <AlertTriangle className="w-4 h-4 mr-1.5" /> Gelmedi (No-Show)
              </Button>

              <Button
                onClick={() => setIsRescheduleOpen(true)}
                disabled={isActionLoading}
                variant="outline"
                size="sm"
              >
                <Calendar className="w-4 h-4 mr-1.5 text-sky-600" /> Yeniden Planla
              </Button>

              <Button
                onClick={() => setIsCancelModalOpen(true)}
                disabled={isActionLoading}
                variant="outline"
                className="text-rose-600 border-rose-200 hover:bg-rose-50"
                size="sm"
              >
                <XCircle className="w-4 h-4 mr-1.5" /> İptal Et
              </Button>
            </div>
          )}
        </div>

        {/* Phase 13 Clinical Workflow Quick Action Toolbar */}
        <div className="flex flex-wrap gap-2 p-3 bg-gray-50 border rounded-xl">
          <Button onClick={() => setIsIntakeModalOpen(true)} variant="outline" size="sm">
            <ShieldAlert className="w-4 h-4 mr-1.5 text-indigo-600" /> Anamnez & Risk İncele
          </Button>
          <Button onClick={() => setIsDocumentUploadOpen(true)} variant="outline" size="sm">
            <Upload className="w-4 h-4 mr-1.5 text-sky-600" /> Röntgen / Belge Yükle
          </Button>
          <Button onClick={() => setIsAssignConsentOpen(true)} variant="outline" size="sm">
            <FileCheck className="w-4 h-4 mr-1.5 text-amber-600" /> Onam Formu Gönder
          </Button>
          <Button onClick={() => setIsNoteModalOpen(true)} variant="outline" size="sm">
            <PlusCircle className="w-4 h-4 mr-1.5 text-emerald-600" /> Klinik Not Ekle
          </Button>
          <Button onClick={() => setIsProcedureModalOpen(true)} variant="outline" size="sm">
            <Activity className="w-4 h-4 mr-1.5 text-rose-600" /> Yapılan İşlem Kaydet
          </Button>
        </div>
      </Card>

      {/* Tabs Bar */}
      <div className="flex gap-2 border-b">
        <button
          onClick={() => setActiveTab('SUMMARY')}
          className={`pb-2 px-4 font-semibold text-sm transition-colors border-b-2 ${
            activeTab === 'SUMMARY' ? 'border-sky-600 text-sky-700' : 'border-transparent text-gray-500 hover:text-gray-700'
          }`}
        >
          Hasta Özeti & İşlemler
        </button>
        <button
          onClick={() => setActiveTab('TIMELINE')}
          className={`pb-2 px-4 font-semibold text-sm transition-colors border-b-2 ${
            activeTab === 'TIMELINE' ? 'border-sky-600 text-sky-700' : 'border-transparent text-gray-500 hover:text-gray-700'
          }`}
        >
          Birleşik Klinik Zaman Tüneli
        </button>
      </div>

      {activeTab === 'SUMMARY' && patientSummary && (
        <Card className="p-6 space-y-6">
          <h2 className="text-lg font-bold text-gray-900 border-b pb-3 flex items-center gap-2">
            <User className="w-5 h-5 text-emerald-600" />
            Hasta Klinik Özeti & Geçmişi
          </h2>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-sm p-4 bg-emerald-50/50 border border-emerald-100 rounded-xl">
            <div className="flex items-center gap-2 text-gray-700">
              <Phone className="w-4 h-4 text-emerald-700" /> Telefon: {patientSummary.phone}
            </div>
            <div className="flex items-center gap-2 text-gray-700">
              <Mail className="w-4 h-4 text-emerald-700" /> E-posta: {patientSummary.email}
            </div>
          </div>

          {/* Clinical Notes */}
          <div>
            <h3 className="text-sm font-bold text-gray-900 mb-2 flex items-center gap-1.5">
              <FileText className="w-4 h-4 text-gray-600" /> Klinik Notlar ({clinicalNotes.length})
            </h3>
            {clinicalNotes.length === 0 ? (
              <p className="text-xs text-gray-500 italic">Henüz klinik not bulunmuyor.</p>
            ) : (
              <div className="space-y-2 max-h-48 overflow-y-auto">
                {clinicalNotes.map((note: any) => (
                  <div key={note.id} className="p-3 bg-gray-50 rounded-lg text-xs space-y-1 border">
                    <div className="flex justify-between font-semibold text-gray-800">
                      <span>{note.note_type || 'GENERAL'}</span>
                      <span className="text-gray-500">{new Date(note.created_at).toLocaleDateString('tr-TR')}</span>
                    </div>
                    <p className="text-gray-700">{note.content}</p>
                  </div>
                ))}
              </div>
            )}
          </div>
        </Card>
      )}

      {activeTab === 'TIMELINE' && (
        <Card className="p-6">
          <DoctorPatientTimelineTab patientId={appointment.patient_id} />
        </Card>
      )}

      {/* Phase 13 Modals */}
      <DoctorIntakeViewModal
        isOpen={isIntakeModalOpen}
        onClose={() => setIsIntakeModalOpen(false)}
        appointmentId={appointment.id}
        onReviewed={() => fetchDetail()}
      />

      <DoctorDocumentUploadModal
        isOpen={isDocumentUploadOpen}
        onClose={() => setIsDocumentUploadOpen(false)}
        patientId={appointment.patient_id}
        appointmentId={appointment.id}
        onSuccess={() => fetchDetail()}
      />

      <DoctorAssignConsentModal
        isOpen={isAssignConsentOpen}
        onClose={() => setIsAssignConsentOpen(false)}
        patientId={appointment.patient_id}
        appointmentId={appointment.id}
        onSuccess={() => fetchDetail()}
      />

      {/* Existing Modals */}
      {isRescheduleOpen && (
        <RescheduleModal
          isOpen={isRescheduleOpen}
          onClose={() => setIsRescheduleOpen(false)}
          appointment={appointment}
          onSuccess={() => fetchDetail()}
        />
      )}

      {isCancelModalOpen && (
        <Modal isOpen={isCancelModalOpen} onClose={() => setIsCancelModalOpen(false)} title="Randevu İptali">
          <div className="space-y-4">
            <p className="text-xs text-gray-600">Randevuyu iptal etme nedeninizi giriniz:</p>
            <Input
              type="text"
              placeholder="İptal sebebi..."
              value={cancelReason}
              onChange={(e) => setCancelReason(e.target.value)}
            />
            <div className="flex justify-end gap-2">
              <Button variant="outline" onClick={() => setIsCancelModalOpen(false)}>
                Vazgeç
              </Button>
              <Button
                onClick={() => handleStatusUpdate('CANCELLED', cancelReason)}
                disabled={isActionLoading}
                className="bg-rose-600 hover:bg-rose-700 text-white"
              >
                Randevuyu İptal Et
              </Button>
            </div>
          </div>
        </Modal>
      )}

      {isNoteModalOpen && (
        <Modal isOpen={isNoteModalOpen} onClose={() => setIsNoteModalOpen(false)} title="Klinik Not Ekle">
          <form onSubmit={handleAddNote} className="space-y-4">
            <Input
              label="Not Türü"
              type="text"
              value={noteType}
              onChange={(e) => setNoteType(e.target.value)}
            />
            <div>
              <label className="block text-xs font-semibold text-gray-700 mb-1">Not İçeriği</label>
              <textarea
                className="w-full rounded-lg border p-2 text-sm min-h-[100px]"
                value={noteContent}
                onChange={(e) => setNoteContent(e.target.value)}
                required
              />
            </div>
            <div className="flex justify-end gap-2">
              <Button type="button" variant="outline" onClick={() => setIsNoteModalOpen(false)}>
                İptal
              </Button>
              <Button type="submit" disabled={isActionLoading} className="bg-sky-600 hover:bg-sky-700 text-white">
                Notu Kaydet
              </Button>
            </div>
          </form>
        </Modal>
      )}

      {isProcedureModalOpen && (
        <Modal isOpen={isProcedureModalOpen} onClose={() => setIsProcedureModalOpen(false)} title="Uygulanan İşlem Kaydet">
          <form onSubmit={handleRecordProcedure} className="space-y-4">
            <Input
              label="Uygulanan Tedavi / İşlem Adı"
              type="text"
              placeholder="Örn: Kompozit Dolgu - Diş #46"
              value={procedureName}
              onChange={(e) => setProcedureName(e.target.value)}
              required
            />
            <div>
              <label className="block text-xs font-semibold text-gray-700 mb-1">İşlem Notları</label>
              <textarea
                className="w-full rounded-lg border p-2 text-sm min-h-[80px]"
                value={procedureNotes}
                onChange={(e) => setProcedureNotes(e.target.value)}
              />
            </div>
            <div className="flex justify-end gap-2">
              <Button type="button" variant="outline" onClick={() => setIsProcedureModalOpen(false)}>
                İptal
              </Button>
              <Button type="submit" disabled={isActionLoading} className="bg-indigo-600 hover:bg-indigo-700 text-white">
                İşlemi Kaydet
              </Button>
            </div>
          </form>
        </Modal>
      )}

      {appointment && (
        <ClinicalWorkspaceModal
          patient={
            appointment.patient
              ? (appointment.patient as any)
              : ({ id: appointment.patient_id, first_name: 'Hasta', last_name: `#${appointment.patient_id}` } as any)
          }
          isOpen={isClinicalWorkspaceOpen}
          onClose={() => {
            setIsClinicalWorkspaceOpen(false);
            fetchDetail();
          }}
        />
      )}
    </div>
  );
};


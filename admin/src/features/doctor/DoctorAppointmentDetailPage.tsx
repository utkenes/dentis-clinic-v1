import React, { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import {
  Calendar,
  Clock,
  User,
  CheckCircle2,
  XCircle,
  AlertTriangle,
  FileText,
  PlusCircle,
  ArrowLeft,
  Activity,
  Phone,
  Mail,
} from 'lucide-react';
import { Card } from '../../components/ui/Card';
import { Badge } from '../../components/ui/Badge';
import { Button } from '../../components/ui/Button';
import { Input } from '../../components/ui/Input';
import { Modal } from '../../components/ui/Modal';
import { Spinner } from '../../components/ui/Spinner';
import { Appointment, AppointmentStatus, PatientQuickView } from '../../types';
import {
  getDoctorAppointmentDetail,
  updateDoctorAppointmentStatus,
  getPatientQuickView,
  addDoctorClinicalNote,
  recordDoctorProcedure,
} from '../../lib/api/doctorPortalApi';
import { RescheduleModal } from './RescheduleModal';

export const DoctorAppointmentDetailPage: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();

  const [appointment, setAppointment] = useState<Appointment | null>(null);
  const [patientSummary, setPatientSummary] = useState<PatientQuickView | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  // Modals state
  const [isRescheduleOpen, setIsRescheduleOpen] = useState<boolean>(false);
  const [isCancelModalOpen, setIsCancelModalOpen] = useState<boolean>(false);
  const [cancelReason, setCancelReason] = useState<string>('');

  const [isNoteModalOpen, setIsNoteModalOpen] = useState<boolean>(false);
  const [noteContent, setNoteContent] = useState<string>('');
  const [noteType, setNoteType] = useState<string>('EXAMINATION');

  const [isProcedureModalOpen, setIsProcedureModalOpen] = useState<boolean>(false);
  const [procedureName, setProcedureName] = useState<string>('');
  const [procedureNotes, setProcedureNotes] = useState<string>('');

  const [isActionLoading, setIsActionLoading] = useState<boolean>(false);

  const fetchDetail = async () => {
    if (!id) return;
    setIsLoading(true);
    setError(null);
    try {
      const app = await getDoctorAppointmentDetail(parseInt(id, 10));
      setAppointment(app);

      if (app.patient_id) {
        try {
          const summary = await getPatientQuickView(app.patient_id);
          setPatientSummary(summary);
        } catch {
          // Patient summary query fail fallback
        }
      }
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Randevu detayları yüklenemedi.');
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchDetail();
  }, [id]);

  const handleStatusUpdate = async (newStatus: string, reason?: string) => {
    if (!appointment) return;
    setIsActionLoading(true);
    try {
      await updateDoctorAppointmentStatus(appointment.id, { status: newStatus, reason });
      await fetchDetail();
    } catch (err: any) {
      alert(err.response?.data?.detail || 'Randevu durumu güncellenemedi.');
    } finally {
      setIsActionLoading(false);
      setIsCancelModalOpen(false);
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
      <div className="p-6 bg-red-50 text-red-700 rounded-xl space-y-4">
        <p className="font-semibold">{error || 'Randevu bulunamadı.'}</p>
        <Button variant="outline" onClick={() => navigate('/doctor/appointments')}>
          <ArrowLeft className="w-4 h-4 mr-2" /> Listeye Dön
        </Button>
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
          <Badge variant={appointment.status === 'CONFIRMED' ? 'info' : 'default'}>
            {appointment.status}
          </Badge>
        </div>
      </div>

      {/* Main Appointment Card */}
      <Card className="p-6">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-gray-100 pb-6 mb-6">
          <div>
            <h1 className="text-xl font-bold text-gray-900">
              Hasta: {appointment.patient?.first_name} {appointment.patient?.last_name}
            </h1>
            <p className="text-sm text-gray-600 mt-0.5">Hizmet: {appointment.service?.name}</p>
            <div className="flex items-center gap-4 text-xs text-gray-500 mt-2">
              <span className="flex items-center gap-1">
                <Clock className="w-4 h-4 text-emerald-600" />
                {formatDateTime(appointment.start_datetime)} - {formatDateTime(appointment.end_datetime)}
              </span>
            </div>
          </div>

          {/* Status Action Buttons */}
          {appointment.status === AppointmentStatus.CONFIRMED && (
            <div className="flex flex-wrap gap-2">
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

        {appointment.notes && (
          <div className="p-4 bg-gray-50 rounded-xl text-sm text-gray-700 mb-6">
            <span className="font-semibold text-gray-900 block mb-1">Randevu Notları:</span>
            {appointment.notes}
          </div>
        )}

        {/* Clinical Actions Bar */}
        <div className="flex flex-wrap gap-3">
          <Button onClick={() => setIsNoteModalOpen(true)} variant="outline" size="sm">
            <PlusCircle className="w-4 h-4 mr-1.5 text-emerald-600" /> Klinik Not Ekle
          </Button>
          <Button onClick={() => setIsProcedureModalOpen(true)} variant="outline" size="sm">
            <Activity className="w-4 h-4 mr-1.5 text-indigo-600" /> Yapılan İşlem Kaydet
          </Button>
        </div>
      </Card>

      {/* Patient Summary & Care History */}
      {patientSummary && (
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

          {/* Clinical Notes Section */}
          <div>
            <h3 className="text-sm font-bold text-gray-900 mb-2 flex items-center gap-1.5">
              <FileText className="w-4 h-4 text-gray-600" /> Klinik Notlar (
              {patientSummary.clinical_notes.length})
            </h3>
            {patientSummary.clinical_notes.length === 0 ? (
              <p className="text-xs text-gray-500 italic">Henüz klinik not bulunmuyor.</p>
            ) : (
              <div className="space-y-2 max-h-48 overflow-y-auto">
                {patientSummary.clinical_notes.map((note: any) => (
                  <div key={note.id} className="p-3 bg-gray-50 rounded-lg text-xs space-y-1 border">
                    <div className="flex justify-between font-semibold text-gray-800">
                      <span>{note.note_type}</span>
                      <span className="text-gray-500">
                        {new Date(note.created_at).toLocaleDateString('tr-TR')}
                      </span>
                    </div>
                    <p className="text-gray-700">{note.content}</p>
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* Procedures Section */}
          <div>
            <h3 className="text-sm font-bold text-gray-900 mb-2 flex items-center gap-1.5">
              <Activity className="w-4 h-4 text-gray-600" /> Yapılan Tedavi / İşlemler (
              {patientSummary.procedures.length})
            </h3>
            {patientSummary.procedures.length === 0 ? (
              <p className="text-xs text-gray-500 italic">Henüz işlem kaydı bulunmuyor.</p>
            ) : (
              <div className="space-y-2 max-h-48 overflow-y-auto">
                {patientSummary.procedures.map((proc: any) => (
                  <div key={proc.id} className="p-3 bg-gray-50 rounded-lg text-xs space-y-1 border">
                    <div className="flex justify-between font-semibold text-emerald-900">
                      <span>{proc.procedure_name}</span>
                      <span className="text-gray-500">
                        {new Date(proc.performed_at).toLocaleDateString('tr-TR')}
                      </span>
                    </div>
                    {proc.notes && <p className="text-gray-600">{proc.notes}</p>}
                  </div>
                ))}
              </div>
            )}
          </div>
        </Card>
      )}

      {/* Reschedule Modal */}
      <RescheduleModal
        isOpen={isRescheduleOpen}
        onClose={() => setIsRescheduleOpen(false)}
        appointment={appointment}
        onSuccess={fetchDetail}
      />

      {/* Cancel Modal */}
      <Modal
        isOpen={isCancelModalOpen}
        onClose={() => setIsCancelModalOpen(false)}
        title="Randevuyu İptal Et"
      >
        <div className="space-y-4">
          <p className="text-sm text-gray-600">
            Randevuyu iptal etmek istediğinize emin misiniz? Hastaya iptal bildirimi iletilecektir.
          </p>
          <div>
            <label className="block text-xs font-semibold text-gray-700 mb-1">
              İptal Nedeni (Opsiyonel)
            </label>
            <Input
              type="text"
              placeholder="İptal sebebini yazınız..."
              value={cancelReason}
              onChange={(e) => setCancelReason(e.target.value)}
            />
          </div>
          <div className="flex justify-end gap-2 pt-2 border-t">
            <Button variant="outline" onClick={() => setIsCancelModalOpen(false)}>
              Vazgeç
            </Button>
            <Button
              className="bg-rose-600 hover:bg-rose-700 text-white"
              onClick={() => handleStatusUpdate('CANCELLED', cancelReason)}
              disabled={isActionLoading}
            >
              İptal Et
            </Button>
          </div>
        </div>
      </Modal>

      {/* Add Note Modal */}
      <Modal
        isOpen={isNoteModalOpen}
        onClose={() => setIsNoteModalOpen(false)}
        title="Klinik Not Ekle"
      >
        <form onSubmit={handleAddNote} className="space-y-4">
          <div>
            <label className="block text-xs font-semibold text-gray-700 mb-1">Not Türü</label>
            <select
              className="w-full rounded-lg border border-gray-300 p-2 text-sm"
              value={noteType}
              onChange={(e) => setNoteType(e.target.value)}
            >
              <option value="GENERAL">Genel</option>
              <option value="EXAMINATION">Muayene</option>
              <option value="DIAGNOSIS">Teşhis</option>
              <option value="TREATMENT">Tedavi Notu</option>
              <option value="FOLLOW_UP">Kontrol Takip</option>
            </select>
          </div>
          <div>
            <label className="block text-xs font-semibold text-gray-700 mb-1">Not İçeriği</label>
            <textarea
              className="w-full rounded-lg border border-gray-300 p-2.5 text-sm min-h-[100px]"
              placeholder="Hasta muayene/tedavi notlarınızı yazın..."
              value={noteContent}
              onChange={(e) => setNoteContent(e.target.value)}
              required
            />
          </div>
          <div className="flex justify-end gap-2 pt-2 border-t">
            <Button type="button" variant="outline" onClick={() => setIsNoteModalOpen(false)}>
              İptal
            </Button>
            <Button
              type="submit"
              disabled={isActionLoading || !noteContent.trim()}
              className="bg-emerald-600 hover:bg-emerald-700 text-white"
            >
              Kaydet
            </Button>
          </div>
        </form>
      </Modal>

      {/* Record Procedure Modal */}
      <Modal
        isOpen={isProcedureModalOpen}
        onClose={() => setIsProcedureModalOpen(false)}
        title="Yapılan İşlem Kaydet"
      >
        <form onSubmit={handleRecordProcedure} className="space-y-4">
          <div>
            <label className="block text-xs font-semibold text-gray-700 mb-1">İşlem Adı</label>
            <Input
              type="text"
              placeholder="Örn: Kompozit Dolgu, Detertraj..."
              value={procedureName}
              onChange={(e) => setProcedureName(e.target.value)}
              required
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-gray-700 mb-1">İşlem Notları</label>
            <textarea
              className="w-full rounded-lg border border-gray-300 p-2.5 text-sm min-h-[80px]"
              placeholder="İşlem ile ilgili detaylar..."
              value={procedureNotes}
              onChange={(e) => setProcedureNotes(e.target.value)}
            />
          </div>
          <div className="flex justify-end gap-2 pt-2 border-t">
            <Button type="button" variant="outline" onClick={() => setIsProcedureModalOpen(false)}>
              İptal
            </Button>
            <Button
              type="submit"
              disabled={isActionLoading || !procedureName.trim()}
              className="bg-indigo-600 hover:bg-indigo-700 text-white"
            >
              İşlemi Kaydet
            </Button>
          </div>
        </form>
      </Modal>
    </div>
  );
};

import React, { useEffect, useState } from 'react';
import { AlertCircle, CheckCircle2, FileText, Activity, Pill, AlertTriangle } from 'lucide-react';
import { Modal } from '../../components/ui/Modal';
import { Button } from '../../components/ui/Button';
import { Badge } from '../../components/ui/Badge';
import { Spinner } from '../../components/ui/Spinner';
import { PatientIntake, IntakeWarnings, IntakeStatus } from '../../types';
import { getDoctorAppointmentIntake, reviewDoctorAppointmentIntake } from '../../lib/api/phase13Api';

interface DoctorIntakeViewModalProps {
  isOpen: boolean;
  onClose: () => void;
  appointmentId: number;
  onReviewed?: () => void;
}

export const DoctorIntakeViewModal: React.FC<DoctorIntakeViewModalProps> = ({
  isOpen,
  onClose,
  appointmentId,
  onReviewed,
}) => {
  const [intake, setIntake] = useState<PatientIntake | null>(null);
  const [warnings, setWarnings] = useState<IntakeWarnings | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [isReviewing, setIsReviewing] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  const fetchIntake = async () => {
    if (!appointmentId || !isOpen) return;
    setIsLoading(true);
    setError(null);
    try {
      const data = await getDoctorAppointmentIntake(appointmentId);
      setIntake(data.intake);
      setWarnings(data.warnings);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Anamnez verileri yüklenemedi.');
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchIntake();
  }, [appointmentId, isOpen]);

  const handleReview = async () => {
    setIsReviewing(true);
    try {
      await reviewDoctorAppointmentIntake(appointmentId);
      if (onReviewed) onReviewed();
      onClose();
    } catch (err: any) {
      alert(err.response?.data?.detail || 'İnceleme onaylanamadı.');
    } finally {
      setIsReviewing(false);
    }
  };

  return (
    <Modal isOpen={isOpen} onClose={onClose} title="Hasta Anamnez Formu & Tıbbi Risk İncelemesi">
      {isLoading ? (
        <div className="flex justify-center py-8">
          <Spinner />
        </div>
      ) : error || !intake ? (
        <div className="p-4 bg-red-50 text-red-700 text-sm rounded-lg">{error || 'Form bulunamadı.'}</div>
      ) : (
        <div className="space-y-4 max-h-[75vh] overflow-y-auto pr-1">
          {/* Prominent Risk Warning Banners */}
          {warnings && warnings.warning_list.length > 0 && (
            <div className="p-3 bg-red-50 border border-red-200 rounded-xl space-y-1">
              <p className="text-xs font-bold text-red-900 uppercase flex items-center gap-1.5">
                <AlertCircle className="w-4 h-4 text-red-600" />
                Tıbbi Risk Uarıları ({warnings.warning_list.length})
              </p>
              <ul className="space-y-1 pl-2">
                {warnings.warning_list.map((warn, idx) => (
                  <li key={idx} className="text-xs font-bold text-red-800">
                    {warn}
                  </li>
                ))}
              </ul>
            </div>
          )}

          <div className="flex items-center justify-between p-3 bg-gray-50 rounded-lg text-xs">
            <span className="font-semibold text-gray-700">Form Durumu:</span>
            <Badge variant={intake.status === IntakeStatus.REVIEWED ? 'success' : 'warning'}>
              {intake.status} (v{intake.version})
            </Badge>
          </div>

          {/* Render Sections */}
          <div className="space-y-3 text-xs">
            {intake.medical_history && (
              <div className="p-3 border rounded-lg bg-white space-y-1">
                <p className="font-bold text-gray-900 flex items-center gap-1">
                  <Activity className="w-4 h-4 text-sky-600" /> Tıbbi Geçmiş:
                </p>
                <p className="text-gray-700">{JSON.stringify(intake.medical_history)}</p>
              </div>
            )}

            {intake.medications && (
              <div className="p-3 border rounded-lg bg-white space-y-1">
                <p className="font-bold text-gray-900 flex items-center gap-1">
                  <Pill className="w-4 h-4 text-indigo-600" /> Kullanılan İlaçlar:
                </p>
                <p className="text-gray-700">{JSON.stringify(intake.medications)}</p>
              </div>
            )}

            {intake.allergies && (
              <div className="p-3 border rounded-lg bg-white space-y-1">
                <p className="font-bold text-gray-900 flex items-center gap-1">
                  <AlertTriangle className="w-4 h-4 text-amber-600" /> Alerjiler:
                </p>
                <p className="text-gray-700">{JSON.stringify(intake.allergies)}</p>
              </div>
            )}

            {intake.dental_complaint && (
              <div className="p-3 border rounded-lg bg-white space-y-1">
                <p className="font-bold text-gray-900 flex items-center gap-1">
                  <FileText className="w-4 h-4 text-emerald-600" /> Şikayet & Ağrı:
                </p>
                <p className="text-gray-700">{JSON.stringify(intake.dental_complaint)}</p>
              </div>
            )}
          </div>

          {/* Action Footer */}
          <div className="flex justify-end gap-2 pt-3 border-t">
            <Button variant="outline" onClick={onClose}>
              Kapat
            </Button>
            {intake.status !== IntakeStatus.NOT_STARTED && intake.status !== IntakeStatus.REVIEWED && (
              <Button
                onClick={handleReview}
                disabled={isReviewing}
                className="bg-emerald-600 hover:bg-emerald-700 text-white"
              >
                <CheckCircle2 className="w-4 h-4 mr-1.5" />
                {isReviewing ? 'Kaydediliyor...' : 'İncelendi Olarak İşaretle'}
              </Button>
            )}
          </div>
        </div>
      )}
    </Modal>
  );
};

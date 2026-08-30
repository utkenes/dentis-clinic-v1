import React, { useEffect, useState } from 'react';
import { CheckCircle2 } from 'lucide-react';
import { Modal } from '../../components/ui/Modal';
import { Button } from '../../components/ui/Button';
import { Spinner } from '../../components/ui/Spinner';
import { PatientIntake, IntakeWarnings, IntakeStatus } from '../../types';
import { PatientIntakeSummary } from '../../components/intake/PatientIntakeSummary';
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
          {/* Render Structured Human-Readable Intake Summary */}
          <PatientIntakeSummary intake={intake} warnings={warnings} />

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

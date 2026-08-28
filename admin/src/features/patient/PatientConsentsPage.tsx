import React, { useEffect, useState } from 'react';
import { CheckCircle2, XCircle, Clock, Eye } from 'lucide-react';
import { Card } from '../../components/ui/Card';
import { Badge } from '../../components/ui/Badge';
import { Button } from '../../components/ui/Button';
import { Modal } from '../../components/ui/Modal';
import { Spinner } from '../../components/ui/Spinner';
import { PatientConsent, ConsentStatus } from '../../types';
import { getPatientConsents, respondToPatientConsent } from '../../lib/api/phase13Api';

export const PatientConsentsPage: React.FC = () => {
  const [consents, setConsents] = useState<PatientConsent[]>([]);
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  // Active consent reader modal state
  const [activeConsent, setActiveConsent] = useState<PatientConsent | null>(null);
  const [isResponding, setIsResponding] = useState<boolean>(false);
  const [patientNameInput, setPatientNameInput] = useState<string>('');

  const fetchConsents = async () => {
    setIsLoading(true);
    setError(null);
    try {
      const data = await getPatientConsents();
      setConsents(data);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Onam formları yüklenemedi.');
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchConsents();
  }, []);

  const handleRespond = async (action: 'ACCEPT' | 'DECLINE') => {
    if (!activeConsent) return;
    setIsResponding(true);
    try {
      await respondToPatientConsent(activeConsent.id, {
        action,
        patient_name_snapshot: patientNameInput.trim() || undefined,
      });
      setActiveConsent(null);
      await fetchConsents();
    } catch (err: any) {
      alert(err.response?.data?.detail || 'İşlem gerçekleştirilemedi.');
    } finally {
      setIsResponding(false);
    }
  };

  const getStatusBadge = (status: ConsentStatus) => {
    switch (status) {
      case ConsentStatus.ACCEPTED:
        return <Badge variant="success">Onaylandı (ACCEPTED)</Badge>;
      case ConsentStatus.DECLINED:
        return <Badge variant="danger">Reddedildi (DECLINED)</Badge>;
      case ConsentStatus.PENDING:
        return <Badge variant="warning">Onay Bekliyor (PENDING)</Badge>;
      default:
        return <Badge variant="default">{status}</Badge>;
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Dijital Onam Formlarım</h1>
          <p className="text-sm text-gray-500">
            Tedavi ve tıbbi müdahaleler öncesinde onayınıza sunulan veya imzaladığınız onam metinleri.
          </p>
        </div>
      </div>

      {isLoading ? (
        <div className="flex justify-center py-12">
          <Spinner size="lg" />
        </div>
      ) : error ? (
        <div className="p-4 bg-red-50 text-red-700 rounded-xl">{error}</div>
      ) : consents.length === 0 ? (
        <Card className="p-12 text-center text-gray-500">
          Tarafınıza tanımlanmış onam formu bulunmamaktadır.
        </Card>
      ) : (
        <div className="space-y-3">
          {consents.map((consent) => (
            <Card key={consent.id} className="p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4 border">
              <div className="space-y-1">
                <div className="flex items-center gap-3">
                  {getStatusBadge(consent.status)}
                  <span className="text-xs text-gray-500">Versiyon: v{consent.template_version}</span>
                </div>
                <h3 className="text-base font-bold text-gray-900 mt-1">
                  Onam Metni #{consent.id}
                </h3>
                <p className="text-xs text-gray-500 flex items-center gap-1">
                  <Clock className="w-3.5 h-3.5" />
                  Oluşturulma: {new Date(consent.created_at).toLocaleDateString('tr-TR')}
                </p>
              </div>

              <Button
                onClick={() => {
                  setActiveConsent(consent);
                  setPatientNameInput(consent.patient_name_snapshot || '');
                }}
                className="bg-sky-600 hover:bg-sky-700 text-white self-start sm:self-center"
                size="sm"
              >
                <Eye className="w-4 h-4 mr-1.5" /> Metni Oku & İşlem Yap
              </Button>
            </Card>
          ))}
        </div>
      )}

      {/* Consent Reader Modal */}
      {activeConsent && (
        <Modal
          isOpen={!!activeConsent}
          onClose={() => setActiveConsent(null)}
          title={`Onam Formu Detayı (v${activeConsent.template_version})`}
        >
          <div className="space-y-4 max-h-[70vh] overflow-y-auto pr-1">
            <div className="p-4 bg-gray-50 border rounded-xl text-sm font-mono whitespace-pre-wrap leading-relaxed text-gray-800">
              {activeConsent.content_snapshot}
            </div>

            {activeConsent.status === ConsentStatus.PENDING ? (
              <div className="p-4 bg-amber-50 border border-amber-200 rounded-xl space-y-3 text-xs text-amber-900">
                <p className="font-semibold text-sm">Onay Beyanı:</p>
                <p>
                  Yukarıdaki onam metnini okudum, anladım ve kabul ediyorum. Karar anı anlık görüntüsü (snapshot) sistemde güvenli şekilde saklanacaktır.
                </p>

                <div>
                  <label className="block font-semibold mb-1">Ad Soyad İmza Beyanı (İsteğe Bağlı)</label>
                  <input
                    type="text"
                    className="w-full p-2 border border-amber-300 rounded-lg text-sm bg-white"
                    placeholder="Adınızı ve Soyadınızı yazınız..."
                    value={patientNameInput}
                    onChange={(e) => setPatientNameInput(e.target.value)}
                  />
                </div>

                <div className="flex justify-end gap-2 pt-2">
                  <Button
                    type="button"
                    variant="outline"
                    className="text-rose-600 border-rose-200 hover:bg-rose-50"
                    onClick={() => handleRespond('DECLINE')}
                    disabled={isResponding}
                  >
                    <XCircle className="w-4 h-4 mr-1.5" /> Reddet
                  </Button>
                  <Button
                    type="button"
                    className="bg-emerald-600 hover:bg-emerald-700 text-white"
                    onClick={() => handleRespond('ACCEPT')}
                    disabled={isResponding}
                  >
                    <CheckCircle2 className="w-4 h-4 mr-1.5" /> Okudum, Onaylıyorum
                  </Button>
                </div>
              </div>
            ) : (
              <div className="p-4 bg-emerald-50 border border-emerald-200 rounded-xl space-y-1 text-xs text-emerald-900">
                <p className="font-semibold text-sm flex items-center gap-1.5">
                  <CheckCircle2 className="w-4 h-4 text-emerald-600" />
                  Bu onam formu {activeConsent.accepted_at ? new Date(activeConsent.accepted_at).toLocaleString('tr-TR') : 'belirtilen tarihte'} yanıtlanmıştır.
                </p>
                {activeConsent.patient_name_snapshot && <p>İmza İsim Beyanı: {activeConsent.patient_name_snapshot}</p>}
                <p className="text-emerald-700 italic">İmzalanmış metin anlık görüntüsü sabittir ve değiştirilemez.</p>
              </div>
            )}
          </div>
        </Modal>
      )}
    </div>
  );
};

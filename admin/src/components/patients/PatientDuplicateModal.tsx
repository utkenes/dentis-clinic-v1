import React, { useState, useEffect } from 'react';
import { Users, GitMerge, Check, X } from 'lucide-react';
import { PatientDuplicateMatch } from '../../types';
import api from '../../lib/api/axios';


interface PatientDuplicateModalProps {
  isOpen: boolean;
  onClose: () => void;
}

export const PatientDuplicateModal: React.FC<PatientDuplicateModalProps> = ({ isOpen, onClose }) => {
  const [duplicates, setDuplicates] = useState<PatientDuplicateMatch[]>([]);
  const [loading, setLoading] = useState(true);
  const [merging, setMerging] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const fetchDuplicates = async () => {
    try {
      setLoading(true);
      const res = await api.get<PatientDuplicateMatch[]>('/admin/patients/duplicates');
      setDuplicates(res.data);
    } catch (err: any) {
      setError('Duplike hasta taraması başarısız.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (isOpen) {
      fetchDuplicates();
    }
  }, [isOpen]);

  if (!isOpen) return null;

  const handleMerge = async (primaryId: number, secondaryId: number) => {
    if (!window.confirm('Bu hasta kayıtlarını birleştirmek istediğinize emin misiniz? İkincil hasta arşivlenecektir.')) {
      return;
    }

    setMerging(true);
    try {
      await api.post('/admin/patients/merge', {
        primary_patient_id: primaryId,
        secondary_patient_id: secondaryId,
      });

      alert('Hasta kayıtları başarıyla birleştirildi.');
      fetchDuplicates();
    } catch (err: any) {
      const msg = err.response?.data?.message || err.response?.data?.detail || 'Birleştirme başarısız.';
      alert(msg);
    } finally {
      setMerging(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/60 backdrop-blur-sm p-4">
      <div className="bg-white rounded-2xl shadow-xl max-w-3xl w-full overflow-hidden border border-slate-100 animate-in fade-in zoom-in duration-200">
        <div className="flex justify-between items-center px-6 py-4 border-b border-slate-100 bg-amber-50/40">
          <div className="flex items-center gap-2 text-amber-900 font-semibold">
            <Users className="w-5 h-5 text-amber-600" />
            <span>Mükerrer (Duplike) Hasta Taraması & Birleştirme</span>
          </div>
          <button onClick={onClose} className="text-slate-400 hover:text-slate-600 rounded-lg p-1">
            <X className="w-5 h-5" />
          </button>
        </div>

        <div className="p-6 max-h-[70vh] overflow-y-auto space-y-4">
          {error && <div className="p-3 bg-red-50 text-red-700 text-sm rounded-xl">{error}</div>}

          {loading ? (
            <div className="text-center py-8 text-sm text-slate-400">Duplike kayıtlar taranıyor...</div>
          ) : duplicates.length === 0 ? (
            <div className="text-center py-8 text-sm text-slate-500 flex flex-col items-center gap-2">
              <Check className="w-8 h-8 text-emerald-500 bg-emerald-50 p-1.5 rounded-full" />
              <span>Sistemde mükerrer hasta kaydı bulunamadı.</span>
            </div>
          ) : (
            <div className="space-y-3">
              {duplicates.map((match, idx) => (
                <div key={idx} className="p-4 rounded-xl border border-slate-200 bg-slate-50/50 space-y-3">
                  <div className="flex items-center justify-between">
                    <span className="px-2.5 py-1 text-xs font-semibold rounded-lg bg-amber-100 text-amber-800">
                      Eşleşme Kriteri: {match.match_reason}
                    </span>
                    <button
                      onClick={() => handleMerge(match.primary_patient.id, match.duplicate_patient.id)}
                      disabled={merging}
                      className="px-3 py-1.5 text-xs font-medium text-white bg-amber-600 hover:bg-amber-700 rounded-lg flex items-center gap-1.5 transition-colors"
                    >
                      <GitMerge className="w-3.5 h-3.5" />
                      <span>Kayıtları Birleştir</span>
                    </button>
                  </div>

                  <div className="grid grid-cols-2 gap-4 text-xs">
                    <div className="p-3 bg-white rounded-lg border border-slate-200">
                      <div className="font-semibold text-slate-800 mb-1">Birincil Kayıt (ID #{match.primary_patient.id})</div>
                      <div>Ad Soyad: {match.primary_patient.first_name} {match.primary_patient.last_name}</div>
                      <div>Tel: {match.primary_patient.phone}</div>
                      <div>E-posta: {match.primary_patient.email}</div>
                    </div>

                    <div className="p-3 bg-white rounded-lg border border-slate-200">
                      <div className="font-semibold text-slate-800 mb-1">İkincil Kayıt (ID #{match.duplicate_patient.id})</div>
                      <div>Ad Soyad: {match.duplicate_patient.first_name} {match.duplicate_patient.last_name}</div>
                      <div>Tel: {match.duplicate_patient.phone}</div>
                      <div>E-posta: {match.duplicate_patient.email}</div>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

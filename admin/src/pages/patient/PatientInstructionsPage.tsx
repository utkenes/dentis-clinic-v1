import React, { useState, useEffect } from 'react';
import { FileCheck, AlertCircle, BookOpen } from 'lucide-react';
import { instructionsApi } from '../../lib/api/instructionsApi';
import { PatientInstructionResponse } from '../../types';

export const PatientInstructionsPage: React.FC = () => {
  const [instructions, setInstructions] = useState<PatientInstructionResponse[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchInstructions = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await instructionsApi.getPatientInstructions();
      setInstructions(data);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Bakım talimatlarınız yüklenemedi.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchInstructions();
  }, []);

  return (
    <div className="p-6 max-w-4xl mx-auto space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900 flex items-center gap-2">
          <FileCheck className="w-6 h-6 text-emerald-600" />
          Tedavi Sonrası Bakım Talimatlarım
        </h1>
        <p className="text-sm text-gray-500">Tedaviniz sonrasında uymanız gereken hekim önerileri ve rehberler.</p>
      </div>

      {loading ? (
        <div className="flex items-center justify-center p-12">
          <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-emerald-600" />
        </div>
      ) : error ? (
        <div className="p-4 bg-red-50 text-red-700 rounded-lg flex items-center justify-between">
          <div className="flex items-center gap-2">
            <AlertCircle className="w-5 h-5 text-red-500" />
            <span>{error}</span>
          </div>
          <button onClick={fetchInstructions} className="px-3 py-1 bg-red-100 hover:bg-red-200 rounded text-sm font-medium">
            Tekrar Dene
          </button>
        </div>
      ) : instructions.length === 0 ? (
        <div className="text-center py-12 bg-gray-50 rounded-xl border border-dashed border-gray-300">
          <BookOpen className="w-12 h-12 text-gray-400 mx-auto mb-3" />
          <h4 className="text-base font-medium text-gray-900">Tanımlı bakım talimatınız bulunmuyor</h4>
          <p className="text-sm text-gray-500 mt-1">Hekiminiz tedavi sonrası talimat verdiğinde burada görüntülenecektir.</p>
        </div>
      ) : (
        <div className="space-y-4">
          {instructions.map((inst) => (
            <div key={inst.id} className="bg-white border border-gray-200 rounded-xl p-5 shadow-sm space-y-3">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 border-b border-gray-100 pb-2">
                <h3 className="font-bold text-base text-gray-900">{inst.title}</h3>
                <span className="text-xs text-gray-500">
                  Tarih: {new Date(inst.issued_at).toLocaleDateString('tr-TR')}
                </span>
              </div>
              {inst.doctor && (
                <div className="text-xs text-emerald-700 font-medium">
                  Hekim: Dr. {inst.doctor.first_name} {inst.doctor.last_name}
                </div>
              )}
              <div className="bg-emerald-50/50 p-4 rounded-lg text-sm text-gray-800 whitespace-pre-wrap font-sans leading-relaxed border border-emerald-100">
                {inst.content_snapshot}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};

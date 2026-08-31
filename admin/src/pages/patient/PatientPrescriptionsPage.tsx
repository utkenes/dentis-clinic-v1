import React, { useState, useEffect } from 'react';
import { Pill, AlertCircle } from 'lucide-react';
import { prescriptionsApi } from '../../lib/api/prescriptionsApi';
import { PrescriptionResponse } from '../../types';
import { Badge } from '../../components/ui/Badge';

export const PatientPrescriptionsPage: React.FC = () => {
  const [prescriptions, setPrescriptions] = useState<PrescriptionResponse[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchPrescriptions = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await prescriptionsApi.getPatientPrescriptions();
      setPrescriptions(data);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Reçeteleriniz yüklenemedi.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchPrescriptions();
  }, []);

  return (
    <div className="p-6 max-w-4xl mx-auto space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900 flex items-center gap-2">
          <Pill className="w-6 h-6 text-blue-600" />
          Reçetelerim
        </h1>
        <p className="text-sm text-gray-500">Hekiminiz tarafından yazılan ve onaylanan ilaç reçeteleriniz.</p>
      </div>

      {loading ? (
        <div className="flex items-center justify-center p-12">
          <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600" />
        </div>
      ) : error ? (
        <div className="p-4 bg-red-50 text-red-700 rounded-lg flex items-center justify-between">
          <div className="flex items-center gap-2">
            <AlertCircle className="w-5 h-5 text-red-500" />
            <span>{error}</span>
          </div>
          <button onClick={fetchPrescriptions} className="px-3 py-1 bg-red-100 hover:bg-red-200 rounded text-sm font-medium">
            Tekrar Dene
          </button>
        </div>
      ) : prescriptions.length === 0 ? (
        <div className="text-center py-12 bg-gray-50 rounded-xl border border-dashed border-gray-300">
          <Pill className="w-12 h-12 text-gray-400 mx-auto mb-3" />
          <h4 className="text-base font-medium text-gray-900">Kayıtlı reçeteniz bulunmuyor</h4>
          <p className="text-sm text-gray-500 mt-1">Hekiminiz reçete düzenlediğinde burada görüntülenecektir.</p>
        </div>
      ) : (
        <div className="space-y-4">
          {prescriptions.map((rx) => (
            <div key={rx.id} className="bg-white border border-gray-200 rounded-xl p-5 shadow-sm space-y-4">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 border-b border-gray-100 pb-3">
                <div className="flex items-center gap-3">
                  <span className="font-mono text-xs font-semibold px-2.5 py-1 bg-blue-50 text-blue-700 rounded-md">
                    #RX-{rx.id}
                  </span>
                  <Badge variant="success">Resmileşti</Badge>
                  <span className="text-xs text-gray-500">
                    Onay Tarihi: {rx.issued_at ? new Date(rx.issued_at).toLocaleDateString('tr-TR') : new Date(rx.created_at).toLocaleDateString('tr-TR')}
                  </span>
                </div>
                {rx.doctor && (
                  <span className="text-xs text-gray-600 font-medium">
                    Hekim: Dr. {rx.doctor.first_name} {rx.doctor.last_name}
                  </span>
                )}
              </div>

              {rx.notes && (
                <div className="text-sm bg-blue-50/50 p-3 rounded-lg text-blue-900 border border-blue-100">
                  <strong>Hekim Notu:</strong> {rx.notes}
                </div>
              )}

              <div className="divide-y divide-gray-100 border border-gray-100 rounded-lg overflow-hidden">
                <div className="bg-gray-50 px-4 py-2 text-xs font-semibold text-gray-500 grid grid-cols-12 gap-2">
                  <span className="col-span-4">İlaç Adı</span>
                  <span className="col-span-2">Doz</span>
                  <span className="col-span-3">Kullanım Sıklığı</span>
                  <span className="col-span-3">Kullanım Talimatı</span>
                </div>
                {rx.items.map((item) => (
                  <div key={item.id} className="px-4 py-2.5 text-sm text-gray-800 grid grid-cols-12 gap-2 items-center">
                    <span className="col-span-4 font-medium text-gray-900">{item.medication_name}</span>
                    <span className="col-span-2 text-gray-600">{item.dosage}</span>
                    <span className="col-span-3 text-gray-600">{item.frequency} ({item.duration})</span>
                    <span className="col-span-3 text-gray-500 italic text-xs">{item.instructions || '-'}</span>
                  </div>
                ))}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};

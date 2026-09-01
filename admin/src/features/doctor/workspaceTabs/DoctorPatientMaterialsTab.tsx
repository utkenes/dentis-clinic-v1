import React, { useState, useEffect } from 'react';
import { Package, RefreshCw } from 'lucide-react';
import { inventoryApi } from '../../../lib/api/inventoryApi';
import { ProcedureMaterialUsage } from '../../../types/inventory';

interface Props {
  patientId: number;
}

export const DoctorPatientMaterialsTab: React.FC<Props> = ({ patientId }) => {
  const [materialUsages, setMaterialUsages] = useState<ProcedureMaterialUsage[]>([]);
  const [, setLoading] = useState(true);


  const fetchUsages = async () => {
    setLoading(true);
    try {
      // Fetch usages for patient
      const res = await inventoryApi.getAppointmentMaterialUsages(patientId); // or patient level
      setMaterialUsages(res);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchUsages();
  }, [patientId]);

  return (
    <div className="space-y-6 text-xs">
      <div className="flex items-center justify-between border-b pb-3">
        <h3 className="font-bold text-gray-900 text-sm flex items-center gap-2">
          <Package className="w-4 h-4 text-sky-600" />
          Hasta Bazlı Tüketilen Klinik Malzemeler & Alet İzi
        </h3>
        <button
          onClick={fetchUsages}
          className="flex items-center gap-1 text-gray-500 hover:text-gray-800"
        >
          <RefreshCw className="w-3.5 h-3.5" /> Yenile
        </button>
      </div>

      <div className="space-y-3">
        <div className="font-bold text-gray-700">Kayıtlı Malzeme Tüketim Geçmişi:</div>
        {materialUsages.length === 0 ? (
          <p className="text-gray-400 italic py-4">Bu hastaya ait kaydedilmiş malzeme tüketimi bulunmuyor.</p>
        ) : (
          <div className="space-y-2">
            {materialUsages.map((m) => (
              <div key={m.id} className="p-3 bg-gray-50 border rounded-xl flex justify-between items-center">
                <div>
                  <div className="font-bold text-gray-900">{m.inventory_item_name || `Malzeme #${m.inventory_item_id}`}</div>
                  <div className="text-[11px] text-gray-500">
                    Tarih: {new Date(m.created_at).toLocaleString('tr-TR')}
                    {m.lot_number && ` • Lot: ${m.lot_number}`}
                    {m.appointment_id && ` • Randevu #${m.appointment_id}`}
                  </div>
                </div>
                <div className="font-extrabold text-sky-700 text-sm">
                  {m.quantity} {m.inventory_unit || 'Adet'}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};

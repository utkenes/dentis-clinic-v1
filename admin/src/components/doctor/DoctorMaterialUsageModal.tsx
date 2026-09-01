import React, { useState, useEffect } from 'react';
import { Package, Check } from 'lucide-react';
import { inventoryApi } from '../../lib/api/inventoryApi';
import { InventoryItem, ProcedureMaterialUsage } from '../../types/inventory';

interface Props {
  isOpen: boolean;
  appointmentId: number;
  patientId: number;
  onClose: () => void;
  onSuccess: () => void;
}

export const DoctorMaterialUsageModal: React.FC<Props> = ({
  isOpen,
  appointmentId,
  patientId,
  onClose,
  onSuccess,
}) => {
  const [materials, setMaterials] = useState<InventoryItem[]>([]);
  const [usages, setUsages] = useState<ProcedureMaterialUsage[]>([]);
  const [, setLoading] = useState(true);


  // Selected state
  const [selectedItemId, setSelectedItemId] = useState<number | undefined>();
  const [selectedLotId, setSelectedLotId] = useState<number | undefined>();
  const [quantity, setQuantity] = useState<string>('1');
  const [submitting, setSubmitting] = useState(false);

  const fetchMaterialsAndUsages = async () => {
    try {
      const [mats, uList] = await Promise.all([
        inventoryApi.getAvailableMaterials(),
        inventoryApi.getAppointmentMaterialUsages(appointmentId),
      ]);
      setMaterials(mats);
      setUsages(uList);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (isOpen) {
      setLoading(true);
      fetchMaterialsAndUsages();
    }
  }, [isOpen, appointmentId]);

  if (!isOpen) return null;

  const selectedItem = materials.find((m) => m.id === selectedItemId);
  // Sort lots FEFO
  const itemLots = selectedItem?.lots
    ? [...selectedItem.lots].sort((a, b) => {
        if (!a.expiration_date) return 1;
        if (!b.expiration_date) return -1;
        return new Date(a.expiration_date).getTime() - new Date(b.expiration_date).getTime();
      })
    : [];

  const handleRecordUsage = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedItemId || !quantity || Number(quantity) <= 0) return;

    if (selectedItem?.tracks_lot && !selectedLotId) {
      alert('Bu malzeme lot takiplidir. Lütfen bir lot seçiniz.');
      return;
    }

    setSubmitting(true);
    try {
      await inventoryApi.recordMaterialUsage(appointmentId, {
        patient_id: patientId,
        inventory_item_id: selectedItemId,
        lot_id: selectedLotId,
        quantity: Number(quantity),
      });
      setSelectedItemId(undefined);
      setSelectedLotId(undefined);
      setQuantity('1');
      await fetchMaterialsAndUsages();
      onSuccess();
    } catch (err: any) {
      alert(err.response?.data?.detail || 'Malzeme kullanımı kaydedilemedi.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="fixed inset-0 bg-black/50 z-50 flex items-center justify-center p-4">
      <div className="bg-white rounded-2xl max-w-xl w-full p-6 space-y-4 shadow-xl">
        <div className="flex items-center justify-between border-b pb-3">
          <h3 className="font-bold text-base text-gray-900 flex items-center gap-2">
            <Package className="w-5 h-5 text-sky-600" /> Kullanılan Malzemeler (Koltuğa Bağlı Tüketim)
          </h3>
          <button onClick={onClose} className="text-gray-400 hover:text-gray-600">✕</button>
        </div>

        {/* Existing Usages List */}
        <div className="space-y-2">
          <div className="font-bold text-xs text-gray-700">Bu Randevuda Kullanılan Malzemeler:</div>
          {usages.length === 0 ? (
            <div className="text-xs text-gray-400 italic p-2 bg-gray-50 rounded">
              Henüz bu randevuya malzeme kullanımı kaydedilmedi.
            </div>
          ) : (
            <div className="space-y-1.5 max-h-32 overflow-y-auto">
              {usages.map((u) => (
                <div key={u.id} className="p-2 bg-sky-50/50 border border-sky-100 rounded text-xs flex justify-between items-center">
                  <div>
                    <span className="font-bold text-gray-900">{u.inventory_item_name || `Malzeme #${u.inventory_item_id}`}</span>
                    {u.lot_number && <span className="text-gray-500 text-[11px] ml-2">(Lot: {u.lot_number})</span>}
                  </div>
                  <span className="font-bold text-sky-800">{u.quantity} {u.inventory_unit || 'Adet'}</span>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Add Usage Form */}
        <form onSubmit={handleRecordUsage} className="p-4 bg-gray-50 border rounded-xl space-y-3 text-xs">
          <div className="font-bold text-gray-900 border-b pb-1">Yeni Malzeme Tüketimi Ekle</div>

          <div>
            <label className="font-semibold text-gray-700 block mb-1">Malzeme Seçin *</label>
            <select
              value={selectedItemId || ''}
              onChange={(e) => {
                const val = e.target.value ? Number(e.target.value) : undefined;
                setSelectedItemId(val);
                setSelectedLotId(undefined);
              }}
              className="w-full p-2 border rounded-lg bg-white"
              required
            >
              <option value="">-- Stoktan Malzeme Seçiniz --</option>
              {materials.map((m) => (
                <option key={m.id} value={m.id}>
                  {m.name} (Mevcut Stok: {m.current_stock} {m.unit}) {m.tracks_lot ? '[Lot Takipli]' : ''}
                </option>
              ))}
            </select>
          </div>

          {selectedItem?.tracks_lot && (
            <div>
              <label className="font-semibold text-gray-700 block mb-1">FEFO Lot / Parti Seçin *</label>
              <select
                value={selectedLotId || ''}
                onChange={(e) => setSelectedLotId(e.target.value ? Number(e.target.value) : undefined)}
                className="w-full p-2 border rounded-lg bg-white"
                required
              >
                <option value="">-- Lot Seçiniz (SKT Öncelikli) --</option>
                {itemLots.map((l) => (
                  <option key={l.id} value={l.id}>
                    {l.lot_number} (Bakiye: {l.current_stock}) {l.expiration_date ? `- SKT: ${l.expiration_date}` : ''}
                  </option>
                ))}
              </select>
            </div>
          )}

          <div className="flex gap-3 items-center">
            <div className="w-1/2">
              <label className="font-semibold text-gray-700 block mb-1">Kullanım Miktarı *</label>
              <input
                type="number"
                min="0.1"
                step="any"
                required
                value={quantity}
                onChange={(e) => setQuantity(e.target.value)}
                className="w-full p-2 border rounded-lg bg-white"
              />
            </div>
            <div className="w-1/2 pt-5">
              <button
                type="submit"
                disabled={submitting}
                className="w-full py-2 bg-sky-600 hover:bg-sky-700 text-white rounded-lg font-bold flex items-center justify-center gap-1"
              >
                <Check className="w-4 h-4" /> Kullanımı Kaydet
              </button>
            </div>
          </div>
        </form>

        <div className="flex justify-end pt-2">
          <button
            type="button"
            onClick={onClose}
            className="px-4 py-2 bg-gray-100 hover:bg-gray-200 text-gray-700 rounded-lg text-xs font-semibold"
          >
            Kapat
          </button>
        </div>
      </div>
    </div>
  );
};

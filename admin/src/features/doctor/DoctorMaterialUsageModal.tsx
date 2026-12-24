import React, { useState, useEffect } from 'react';
import { Modal } from '../../components/ui/Modal';
import { Button } from '../../components/ui/Button';
import { Input } from '../../components/ui/Input';
import { inventoryApi } from '../../lib/api/inventoryApi';
import { InventoryItem, InventoryLot } from '../../types/inventory';
import { ShieldAlert } from 'lucide-react';

interface DoctorMaterialUsageModalProps {
  isOpen: boolean;
  onClose: () => void;
  patientId: number;
  patientName: string;
  onSuccess: () => void;
}

export const DoctorMaterialUsageModal: React.FC<DoctorMaterialUsageModalProps> = ({
  isOpen,
  onClose,
  patientId,
  patientName,
  onSuccess,
}) => {
  const [items, setItems] = useState<InventoryItem[]>([]);
  const [lots, setLots] = useState<InventoryLot[]>([]);
  const [selectedItemId, setSelectedItemId] = useState<number | ''>('');
  const [selectedLotId, setSelectedLotId] = useState<number | ''>('');
  const [quantity, setQuantity] = useState<number>(1);
  const [reason, setReason] = useState<string>('Operasyon esnasında kullanıldı');

  const [loadingItems, setLoadingItems] = useState(false);
  const [loadingLots, setLoadingLots] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (isOpen) {
      setLoadingItems(true);
      setError(null);
      inventoryApi
        .getItems()
        .then((res) => setItems(res))
        .catch((err) => setError(err.response?.data?.detail || 'Envanter kalemleri yüklenemedi.'))
        .finally(() => setLoadingItems(false));
    }
  }, [isOpen]);

  useEffect(() => {
    if (selectedItemId) {
      setLoadingLots(true);
      inventoryApi
        .getLots({ inventory_item_id: Number(selectedItemId) })
        .then((res) => setLots(res.filter((l) => l.is_active && l.current_stock > 0)))
        .catch(() => setLots([]))
        .finally(() => setLoadingLots(false));
    } else {
      setLots([]);
    }
  }, [selectedItemId]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedItemId || quantity <= 0) {
      setError('Lütfen geçerli bir malzeme ve miktar seçiniz.');
      return;
    }

    setSubmitting(true);
    setError(null);
    try {
      await inventoryApi.recordStockAdjustment(Number(selectedItemId), {
        quantity: Number(quantity),
        direction: 'OUT',
        lot_id: selectedLotId ? Number(selectedLotId) : undefined,
        reason: `${patientName} (Hasta #${patientId}) tedavisi: ${reason}`,
      });
      onSuccess();
      onClose();
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Malzeme kullanımı kaydedilemedi.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <Modal isOpen={isOpen} onClose={onClose} title={`Malzeme Kullanımı Kaydet — ${patientName}`}>
      <form onSubmit={handleSubmit} className="space-y-4">
        {error && (
          <div className="p-3 bg-red-50 border border-red-200 text-red-700 text-xs rounded-lg flex items-center gap-2">
            <ShieldAlert className="w-4 h-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        {loadingItems ? (
          <div className="py-6 text-center text-xs text-gray-500">Stok kalemleri yükleniyor...</div>
        ) : (
          <>
            <div>
              <label className="block text-xs font-semibold text-gray-700 mb-1">Kullanılan Malzeme / Ürün *</label>
              <select
                className="w-full rounded-lg border border-gray-300 p-2 text-xs bg-white focus:ring-2 focus:ring-emerald-500"
                value={selectedItemId}
                onChange={(e) => setSelectedItemId(e.target.value ? Number(e.target.value) : '')}
                required
              >
                <option value="">-- Malzeme Seçiniz --</option>
                {items.map((item) => (
                  <option key={item.id} value={item.id}>
                    {item.name} ({item.sku}) - Stok: {item.current_stock} {item.unit}
                  </option>
                ))}
              </select>
            </div>

            {selectedItemId !== '' && (
              <div>
                <label className="block text-xs font-semibold text-gray-700 mb-1">
                  Lot / Parti Numarası {loadingLots && '(Yükleniyor...)'}
                </label>
                <select
                  className="w-full rounded-lg border border-gray-300 p-2 text-xs bg-white focus:ring-2 focus:ring-emerald-500"
                  value={selectedLotId}
                  onChange={(e) => setSelectedLotId(e.target.value ? Number(e.target.value) : '')}
                >
                  <option value="">-- Genel Stoktan Kullan (Lot Belirtilmedi) --</option>
                  {lots.map((lot) => (
                    <option key={lot.id} value={lot.id}>
                      Lot #{lot.lot_number} (Stok: {lot.current_stock}) - SKT: {lot.expiration_date || 'Süresiz'}
                    </option>
                  ))}
                </select>
              </div>
            )}

            <div className="grid grid-cols-2 gap-3">
              <Input
                label="Kullanılan Miktar *"
                type="number"
                min="0.1"
                step="any"
                value={quantity}
                onChange={(e) => setQuantity(parseFloat(e.target.value) || 0)}
                required
              />
              <Input
                label="Kullanım Notu / Sebebi"
                type="text"
                value={reason}
                onChange={(e) => setReason(e.target.value)}
              />
            </div>

            <div className="flex justify-end gap-2 pt-2 border-t border-gray-100">
              <Button type="button" variant="outline" onClick={onClose} size="sm">
                İptal
              </Button>
              <Button type="submit" disabled={submitting} className="bg-emerald-600 hover:bg-emerald-700 text-white" size="sm">
                {submitting ? 'Kaydediliyor...' : 'Kullanımı Stoktan Düş'}
              </Button>
            </div>
          </>
        )}
      </form>
    </Modal>
  );
};

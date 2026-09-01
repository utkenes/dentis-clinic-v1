import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import {
  ArrowLeft,
  Plus,
  TrendingUp,
  Trash2,
  Clock,
  SlidersHorizontal,
} from 'lucide-react';
import { inventoryApi } from '../../lib/api/inventoryApi';
import { InventoryItem, StockMovement } from '../../types/inventory';

import { Badge } from '../../components/ui/Badge';
import { Spinner } from '../../components/ui/Spinner';

export const AdminInventoryItemDetailPage: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const itemId = Number(id);

  const [item, setItem] = useState<InventoryItem | null>(null);
  const [movements, setMovements] = useState<StockMovement[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Modals
  const [isStockInModalOpen, setIsStockInModalOpen] = useState(false);
  const [isAdjustModalOpen, setIsAdjustModalOpen] = useState(false);
  const [isWasteModalOpen, setIsWasteModalOpen] = useState(false);
  const [isLotModalOpen, setIsLotModalOpen] = useState(false);

  // Modal Inputs
  const [qtyInput, setQtyInput] = useState<string>('');
  const [reasonInput, setReasonInput] = useState<string>('');
  const [selectedLotId, setSelectedLotId] = useState<number | undefined>();
  const [adjustDirection, setAdjustDirection] = useState<'IN' | 'OUT'>('IN');

  // New Lot Inputs
  const [newLotNumber, setNewLotNumber] = useState('');
  const [newLotExpDate, setNewLotExpDate] = useState('');
  const [newLotInitialStock, setNewLotInitialStock] = useState('0');
  const [newLotNotes, setNewLotNotes] = useState('');

  const [submitting, setSubmitting] = useState(false);

  const fetchItemDetail = async () => {
    if (!itemId) return;
    setError(null);
    try {
      const [itemRes, moveRes] = await Promise.all([
        inventoryApi.getItemDetail(itemId),
        inventoryApi.getMovements({ inventory_item_id: itemId, limit: 50 }),
      ]);
      setItem(itemRes);
      setMovements(moveRes);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Malzeme detayları yüklenemedi.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchItemDetail();
  }, [itemId]);

  const handleStockInSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!qtyInput || Number(qtyInput) <= 0) return;

    setSubmitting(true);
    try {
      await inventoryApi.recordStockIn(itemId, {
        quantity: Number(qtyInput),
        lot_id: selectedLotId,
        reason: reasonInput || undefined,
      });
      setIsStockInModalOpen(false);
      setQtyInput('');
      setReasonInput('');
      setSelectedLotId(undefined);
      await fetchItemDetail();
    } catch (err: any) {
      alert(err.response?.data?.detail || 'Stok girişi kaydedilemedi.');
    } finally {
      setSubmitting(false);
    }
  };

  const handleAdjustSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!qtyInput || Number(qtyInput) <= 0) return;

    setSubmitting(true);
    try {
      await inventoryApi.recordStockAdjustment(itemId, {
        quantity: Number(qtyInput),
        direction: adjustDirection,
        lot_id: selectedLotId,
        reason: reasonInput || undefined,
      });
      setIsAdjustModalOpen(false);
      setQtyInput('');
      setReasonInput('');
      setSelectedLotId(undefined);
      await fetchItemDetail();
    } catch (err: any) {
      alert(err.response?.data?.detail || 'Stok düzeltmesi kaydedilemedi.');
    } finally {
      setSubmitting(false);
    }
  };

  const handleWasteSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!qtyInput || Number(qtyInput) <= 0) return;

    setSubmitting(true);
    try {
      await inventoryApi.recordStockWaste(itemId, {
        quantity: Number(qtyInput),
        lot_id: selectedLotId,
        reason: reasonInput || undefined,
      });
      setIsWasteModalOpen(false);
      setQtyInput('');
      setReasonInput('');
      setSelectedLotId(undefined);
      await fetchItemDetail();
    } catch (err: any) {
      alert(err.response?.data?.detail || 'Fire kaydı oluşturulamadı.');
    } finally {
      setSubmitting(false);
    }
  };

  const handleCreateLot = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newLotNumber.trim()) return;

    setSubmitting(true);
    try {
      await inventoryApi.createLot({
        inventory_item_id: itemId,
        lot_number: newLotNumber.trim(),
        expiration_date: newLotExpDate || undefined,
        initial_stock: Number(newLotInitialStock) || 0,
        notes: newLotNotes.trim() || undefined,
      });
      setIsLotModalOpen(false);
      setNewLotNumber('');
      setNewLotExpDate('');
      setNewLotInitialStock('0');
      setNewLotNotes('');
      await fetchItemDetail();
    } catch (err: any) {
      alert(err.response?.data?.detail || 'Lot oluşturulamadı.');
    } finally {
      setSubmitting(false);
    }
  };

  const handleDisposeLot = async (lotId: number) => {
    if (!confirm('Bu süresi dolmuş lot imha edilip stoktan tamamen düşülecektir. Onaylıyor musunuz?')) return;
    try {
      await inventoryApi.disposeLot(lotId);
      await fetchItemDetail();
    } catch (err: any) {
      alert(err.response?.data?.detail || 'Lot imha işlemi başarısız.');
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-[400px]">
        <Spinner size="lg" />
      </div>
    );
  }

  if (error || !item) {
    return (
      <div className="p-6 max-w-4xl mx-auto text-center space-y-4">
        <div className="p-4 bg-red-50 text-red-700 rounded-xl border border-red-200 text-sm">
          {error || 'Malzeme bulunamadı.'}
        </div>
        <button
          onClick={() => navigate('/admin/inventory')}
          className="px-4 py-2 bg-gray-100 text-gray-700 rounded-lg text-sm font-semibold hover:bg-gray-200"
        >
          Envanter Listesine Dön
        </button>
      </div>
    );
  }

  const isOut = item.current_stock <= 0;
  const isLow = !isOut && item.minimum_stock_level !== null && item.minimum_stock_level !== undefined && item.current_stock <= item.minimum_stock_level;

  return (
    <div className="p-6 max-w-7xl mx-auto space-y-6">
      {/* Top Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <button
            onClick={() => navigate('/admin/inventory')}
            className="p-2 text-gray-500 hover:text-gray-900 hover:bg-gray-100 rounded-lg transition-colors"
          >
            <ArrowLeft className="w-5 h-5" />
          </button>
          <div>
            <h1 className="text-2xl font-bold text-gray-900 flex items-center gap-2">
              {item.name}
              {isOut ? (
                <Badge variant="danger">Stok Tükendi</Badge>
              ) : isLow ? (
                <Badge variant="warning">Stok Az</Badge>
              ) : (
                <Badge variant="success">Stok Yeterli</Badge>
              )}
            </h1>
            <p className="text-xs text-gray-500 mt-0.5">
              SKU: {item.sku || 'N/A'} | Kategori: <strong>{item.category}</strong> | Birim: <strong>{item.unit}</strong>
            </p>
          </div>
        </div>

        {/* Stock Action Buttons */}
        <div className="flex flex-wrap items-center gap-2">
          <button
            onClick={() => {
              setQtyInput('');
              setSelectedLotId(undefined);
              setIsStockInModalOpen(true);
            }}
            className="flex items-center gap-1.5 px-3.5 py-2 bg-emerald-600 hover:bg-emerald-700 text-white rounded-lg text-xs font-bold shadow-sm"
          >
            <TrendingUp className="w-4 h-4" /> Stok Girişi Yap
          </button>

          <button
            onClick={() => {
              setQtyInput('');
              setSelectedLotId(undefined);
              setIsAdjustModalOpen(true);
            }}
            className="flex items-center gap-1.5 px-3.5 py-2 bg-white border border-gray-300 hover:bg-gray-50 text-gray-700 rounded-lg text-xs font-semibold shadow-sm"
          >
            <SlidersHorizontal className="w-4 h-4 text-gray-500" /> Manuel Düzeltme
          </button>

          <button
            onClick={() => {
              setQtyInput('');
              setSelectedLotId(undefined);
              setIsWasteModalOpen(true);
            }}
            className="flex items-center gap-1.5 px-3.5 py-2 bg-rose-50 border border-rose-200 text-rose-700 hover:bg-rose-100 rounded-lg text-xs font-semibold"
          >
            <Trash2 className="w-4 h-4 text-rose-600" /> Fire / Zayiat Kaydet
          </button>

          <button
            onClick={() => setIsLotModalOpen(true)}
            className="flex items-center gap-1.5 px-3.5 py-2 bg-sky-600 hover:bg-sky-700 text-white rounded-lg text-xs font-bold shadow-sm"
          >
            <Plus className="w-4 h-4" /> + Yeni Lot Ekle
          </button>
        </div>
      </div>

      {/* Info Banner Cards */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <div className="bg-white p-4 rounded-xl border border-gray-200 shadow-sm space-y-1">
          <span className="text-xs font-semibold text-gray-500 uppercase">Mevcut Toplam Stok</span>
          <div className="text-3xl font-extrabold text-gray-900">{item.current_stock} <span className="text-sm font-normal text-gray-500">{item.unit}</span></div>
        </div>

        <div className="bg-white p-4 rounded-xl border border-gray-200 shadow-sm space-y-1">
          <span className="text-xs font-semibold text-gray-500 uppercase">Minimum Stok Seviyesi</span>
          <div className="text-2xl font-bold text-gray-700">{item.minimum_stock_level !== null ? item.minimum_stock_level : 'Belirtilmedi'}</div>
        </div>

        <div className="bg-white p-4 rounded-xl border border-gray-200 shadow-sm space-y-1">
          <span className="text-xs font-semibold text-gray-500 uppercase">Takip Tipi</span>
          <div className="text-xs font-medium space-y-0.5 mt-1">
            <div>Lot Takibi: <strong>{item.tracks_lot ? 'Aktif (Evet)' : 'Pasif (Hayır)'}</strong></div>
            <div>SKT Takibi: <strong>{item.tracks_expiration ? 'Aktif (Zorunlu)' : 'Pasif'}</strong></div>
          </div>
        </div>

        <div className="bg-white p-4 rounded-xl border border-gray-200 shadow-sm space-y-1">
          <span className="text-xs font-semibold text-gray-500 uppercase">Kayıtlı Lot Sayısı</span>
          <div className="text-2xl font-bold text-sky-700">{item.lots?.length || 0}</div>
        </div>
      </div>

      {/* Lots Section (FEFO Ordered) */}
      <div className="bg-white p-5 rounded-xl border border-gray-200 shadow-sm space-y-4">
        <div className="flex items-center justify-between border-b pb-3">
          <h3 className="font-bold text-base text-gray-900 flex items-center gap-2">
            <Clock className="w-5 h-5 text-sky-600" />
            Lot / Parti Listesi (FEFO - İlk SKT'si Dolacak Ürün Önce Tüketilir)
          </h3>
          <span className="text-xs text-gray-400 font-medium">
            Sıralama: Son Kullanma Tarihi En Yakın Olandan Uzağa
          </span>
        </div>

        {(!item.lots || item.lots.length === 0) ? (
          <div className="text-center py-6 text-gray-400 text-xs italic">
            Bu malzeme için henüz kaydedilmiş lot bulunmuyor.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs text-gray-600">
              <thead className="bg-gray-50 text-gray-700 font-semibold border-b">
                <tr>
                  <th className="py-2.5 px-4">Lot Numarası</th>
                  <th className="py-2.5 px-4">Son Kullanma Tarihi (SKT)</th>
                  <th className="py-2.5 px-4">Mevcut Bakiyesi</th>
                  <th className="py-2.5 px-4">Kayıt Tarihi</th>
                  <th className="py-2.5 px-4">Durum</th>
                  <th className="py-2.5 px-4 text-right">İşlem</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {item.lots.map((lot) => {
                  const isExpired = lot.expiration_date && new Date(lot.expiration_date) < new Date();
                  return (
                    <tr key={lot.id} className={isExpired ? 'bg-rose-50/40' : ''}>
                      <td className="py-3 px-4 font-bold text-gray-900">{lot.lot_number}</td>
                      <td className="py-3 px-4 font-mono font-medium">
                        {lot.expiration_date ? (
                          <span className={isExpired ? 'text-red-700 font-extrabold' : 'text-gray-800'}>
                            {lot.expiration_date}
                          </span>
                        ) : (
                          <span className="text-gray-400">Süresiz / Belirtilmedi</span>
                        )}
                      </td>
                      <td className="py-3 px-4 font-bold text-sm text-gray-900">{lot.current_stock}</td>
                      <td className="py-3 px-4 text-gray-400">{lot.created_at ? new Date(lot.created_at).toLocaleDateString('tr-TR') : '-'}</td>
                      <td className="py-3 px-4">
                        {!lot.is_active ? (
                          <Badge variant="default">İmha Edildi / Pasif</Badge>
                        ) : isExpired ? (
                          <Badge variant="danger">Süresi Dolmuş</Badge>
                        ) : (
                          <Badge variant="success">Kullanılabilir</Badge>
                        )}
                      </td>
                      <td className="py-3 px-4 text-right">
                        {isExpired && lot.is_active && (
                          <button
                            onClick={() => handleDisposeLot(lot.id)}
                            className="px-2.5 py-1 bg-rose-600 hover:bg-rose-700 text-white rounded text-[11px] font-bold"
                          >
                            İmha Et (Dispose)
                          </button>
                        )}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Stock Movements Ledger for this item */}
      <div className="bg-white p-5 rounded-xl border border-gray-200 shadow-sm space-y-4">
        <h3 className="font-bold text-base text-gray-900 border-b pb-3">
          Stok Hareket Geçmişi (Ledger Log)
        </h3>

        {movements.length === 0 ? (
          <div className="text-center py-6 text-gray-400 text-xs italic">
            Henüz stok hareketi kaydedilmedi.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs text-gray-600">
              <thead className="bg-gray-50 text-gray-700 font-semibold border-b">
                <tr>
                  <th className="py-2.5 px-4">Tarih</th>
                  <th className="py-2.5 px-4">Hareket Türü</th>
                  <th className="py-2.5 px-4">Miktar</th>
                  <th className="py-2.5 px-4">Lot ID / No</th>
                  <th className="py-2.5 px-4">Açıklama / Nedeni</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {movements.map((m) => (
                  <tr key={m.id}>
                    <td className="py-2.5 px-4 font-mono text-gray-500">
                      {new Date(m.created_at).toLocaleString('tr-TR')}
                    </td>
                    <td className="py-2.5 px-4">
                      <span className={`px-2 py-0.5 rounded text-[11px] font-bold ${
                        m.movement_type === 'STOCK_IN' || m.movement_type === 'ADJUSTMENT_IN' || m.movement_type === 'RETURN'
                          ? 'bg-green-100 text-green-800'
                          : 'bg-red-100 text-red-800'
                      }`}>
                        {m.movement_type}
                      </span>
                    </td>
                    <td className="py-2.5 px-4 font-bold text-gray-900">{m.quantity}</td>
                    <td className="py-2.5 px-4 text-gray-500">{m.lot_id ? `#${m.lot_id}` : '-'}</td>
                    <td className="py-2.5 px-4 text-gray-700">{m.reason || '-'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Stock In Modal */}
      {isStockInModalOpen && (
        <div className="fixed inset-0 bg-black/50 z-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl max-w-md w-full p-6 space-y-4 shadow-xl">
            <div className="flex items-center justify-between border-b pb-3">
              <h3 className="font-bold text-base text-gray-900 flex items-center gap-2">
                <TrendingUp className="w-5 h-5 text-emerald-600" /> Stok Girişi Yap ({item.name})
              </h3>
              <button onClick={() => setIsStockInModalOpen(false)} className="text-gray-400 hover:text-gray-600">✕</button>
            </div>

            <form onSubmit={handleStockInSubmit} className="space-y-4 text-xs">
              <div>
                <label className="font-bold text-gray-700 block mb-1">Giriş Miktarı ({item.unit}) *</label>
                <input
                  type="number"
                  required
                  min="0.1"
                  step="any"
                  placeholder="Örn: 10"
                  value={qtyInput}
                  onChange={(e) => setQtyInput(e.target.value)}
                  className="w-full p-2 border rounded-lg focus:ring-2 focus:ring-emerald-500"
                />
              </div>

              {item.lots && item.lots.length > 0 && (
                <div>
                  <label className="font-bold text-gray-700 block mb-1">Eklenecek Lot (İsteğe Bağlı)</label>
                  <select
                    value={selectedLotId || ''}
                    onChange={(e) => setSelectedLotId(e.target.value ? Number(e.target.value) : undefined)}
                    className="w-full p-2 border rounded-lg"
                  >
                    <option value="">Genel Stok (Lot Seçilmeden)</option>
                    {item.lots.map((l) => (
                      <option key={l.id} value={l.id}>
                        {l.lot_number} (Mevcut: {l.current_stock}) {l.expiration_date ? `- SKT: ${l.expiration_date}` : ''}
                      </option>
                    ))}
                  </select>
                </div>
              )}

              <div>
                <label className="font-bold text-gray-700 block mb-1">Giriş Nedeni / İrsaliye Notu</label>
                <input
                  type="text"
                  placeholder="Örn: Tedarikçi İrsaliye #1092"
                  value={reasonInput}
                  onChange={(e) => setReasonInput(e.target.value)}
                  className="w-full p-2 border rounded-lg"
                />
              </div>

              <div className="flex justify-end gap-2 pt-2 border-t">
                <button
                  type="button"
                  onClick={() => setIsStockInModalOpen(false)}
                  className="px-4 py-2 border rounded-lg text-gray-700 hover:bg-gray-50"
                >
                  İptal
                </button>
                <button
                  type="submit"
                  disabled={submitting}
                  className="px-4 py-2 bg-emerald-600 hover:bg-emerald-700 text-white rounded-lg font-bold"
                >
                  {submitting ? 'Kaydediliyor...' : 'Stok Girişini Onayla'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Adjust Modal */}
      {isAdjustModalOpen && (
        <div className="fixed inset-0 bg-black/50 z-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl max-w-md w-full p-6 space-y-4 shadow-xl">
            <div className="flex items-center justify-between border-b pb-3">
              <h3 className="font-bold text-base text-gray-900 flex items-center gap-2">
                <SlidersHorizontal className="w-5 h-5 text-sky-600" /> Stok Manuel Düzeltme
              </h3>
              <button onClick={() => setIsAdjustModalOpen(false)} className="text-gray-400 hover:text-gray-600">✕</button>
            </div>

            <form onSubmit={handleAdjustSubmit} className="space-y-4 text-xs">
              <div>
                <label className="font-bold text-gray-700 block mb-1">Düzeltme Yönü *</label>
                <select
                  value={adjustDirection}
                  onChange={(e) => setAdjustDirection(e.target.value as 'IN' | 'OUT')}
                  className="w-full p-2 border rounded-lg"
                >
                  <option value="IN">Giriş Düzeltmesi (Stok Artır +)</option>
                  <option value="OUT">Çıkış Düzeltmesi (Stok Azalt -)</option>
                </select>
              </div>

              <div>
                <label className="font-bold text-gray-700 block mb-1">Düzeltme Miktarı ({item.unit}) *</label>
                <input
                  type="number"
                  required
                  min="0.1"
                  step="any"
                  placeholder="Örn: 2"
                  value={qtyInput}
                  onChange={(e) => setQtyInput(e.target.value)}
                  className="w-full p-2 border rounded-lg"
                />
              </div>

              {item.lots && item.lots.length > 0 && (
                <div>
                  <label className="font-bold text-gray-700 block mb-1">İlgili Lot</label>
                  <select
                    value={selectedLotId || ''}
                    onChange={(e) => setSelectedLotId(e.target.value ? Number(e.target.value) : undefined)}
                    className="w-full p-2 border rounded-lg"
                  >
                    <option value="">Genel Stok</option>
                    {item.lots.map((l) => (
                      <option key={l.id} value={l.id}>{l.lot_number} (Mevcut: {l.current_stock})</option>
                    ))}
                  </select>
                </div>
              )}

              <div>
                <label className="font-bold text-gray-700 block mb-1">Düzeltme Gerekçesi</label>
                <input
                  type="text"
                  placeholder="Örn: Sayım farkı düzeltmesi"
                  value={reasonInput}
                  onChange={(e) => setReasonInput(e.target.value)}
                  className="w-full p-2 border rounded-lg"
                />
              </div>

              <div className="flex justify-end gap-2 pt-2 border-t">
                <button
                  type="button"
                  onClick={() => setIsAdjustModalOpen(false)}
                  className="px-4 py-2 border rounded-lg text-gray-700 hover:bg-gray-50"
                >
                  İptal
                </button>
                <button
                  type="submit"
                  disabled={submitting}
                  className="px-4 py-2 bg-sky-600 hover:bg-sky-700 text-white rounded-lg font-bold"
                >
                  {submitting ? 'Kaydediliyor...' : 'Düzeltmeyi Kaydet'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Waste Modal */}
      {isWasteModalOpen && (
        <div className="fixed inset-0 bg-black/50 z-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl max-w-md w-full p-6 space-y-4 shadow-xl">
            <div className="flex items-center justify-between border-b pb-3">
              <h3 className="font-bold text-base text-rose-900 flex items-center gap-2">
                <Trash2 className="w-5 h-5 text-rose-600" /> Fire / Zayiat İmha Kaydı
              </h3>
              <button onClick={() => setIsWasteModalOpen(false)} className="text-gray-400 hover:text-gray-600">✕</button>
            </div>

            <form onSubmit={handleWasteSubmit} className="space-y-4 text-xs">
              <div>
                <label className="font-bold text-gray-700 block mb-1">İmha Edilecek Miktar ({item.unit}) *</label>
                <input
                  type="number"
                  required
                  min="0.1"
                  step="any"
                  placeholder="Örn: 1"
                  value={qtyInput}
                  onChange={(e) => setQtyInput(e.target.value)}
                  className="w-full p-2 border rounded-lg focus:ring-2 focus:ring-rose-500"
                />
              </div>

              {item.lots && item.lots.length > 0 && (
                <div>
                  <label className="font-bold text-gray-700 block mb-1">Lot Seçimi</label>
                  <select
                    value={selectedLotId || ''}
                    onChange={(e) => setSelectedLotId(e.target.value ? Number(e.target.value) : undefined)}
                    className="w-full p-2 border rounded-lg"
                  >
                    <option value="">Genel Stok</option>
                    {item.lots.map((l) => (
                      <option key={l.id} value={l.id}>{l.lot_number} (Bakiyesi: {l.current_stock})</option>
                    ))}
                  </select>
                </div>
              )}

              <div>
                <label className="font-bold text-gray-700 block mb-1">İmha / Zayiat Sebebi</label>
                <input
                  type="text"
                  placeholder="Örn: Kırılma / Bozulma"
                  value={reasonInput}
                  onChange={(e) => setReasonInput(e.target.value)}
                  className="w-full p-2 border rounded-lg"
                />
              </div>

              <div className="flex justify-end gap-2 pt-2 border-t">
                <button
                  type="button"
                  onClick={() => setIsWasteModalOpen(false)}
                  className="px-4 py-2 border rounded-lg text-gray-700 hover:bg-gray-50"
                >
                  İptal
                </button>
                <button
                  type="submit"
                  disabled={submitting}
                  className="px-4 py-2 bg-rose-600 hover:bg-rose-700 text-white rounded-lg font-bold"
                >
                  {submitting ? 'Kaydediliyor...' : 'Fire Kaydını Onayla'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* New Lot Modal */}
      {isLotModalOpen && (
        <div className="fixed inset-0 bg-black/50 z-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl max-w-md w-full p-6 space-y-4 shadow-xl">
            <div className="flex items-center justify-between border-b pb-3">
              <h3 className="font-bold text-base text-gray-900 flex items-center gap-2">
                <Plus className="w-5 h-5 text-sky-600" /> Yeni Lot / Parti Tanımla
              </h3>
              <button onClick={() => setIsLotModalOpen(false)} className="text-gray-400 hover:text-gray-600">✕</button>
            </div>

            <form onSubmit={handleCreateLot} className="space-y-4 text-xs">
              <div>
                <label className="font-bold text-gray-700 block mb-1">Lot / Parti Numarası *</label>
                <input
                  type="text"
                  required
                  placeholder="Örn: LOT-2026-X1"
                  value={newLotNumber}
                  onChange={(e) => setNewLotNumber(e.target.value)}
                  className="w-full p-2 border rounded-lg focus:ring-2 focus:ring-sky-500"
                />
              </div>

              <div>
                <label className="font-bold text-gray-700 block mb-1">
                  Son Kullanma Tarihi (SKT) {item.tracks_expiration && <span className="text-red-600">* (Zorunlu)</span>}
                </label>
                <input
                  type="date"
                  required={item.tracks_expiration}
                  value={newLotExpDate}
                  onChange={(e) => setNewLotExpDate(e.target.value)}
                  className="w-full p-2 border rounded-lg"
                />
              </div>

              <div>
                <label className="font-bold text-gray-700 block mb-1">Lot Başlangıç Miktarı ({item.unit})</label>
                <input
                  type="number"
                  min="0"
                  step="any"
                  value={newLotInitialStock}
                  onChange={(e) => setNewLotInitialStock(e.target.value)}
                  className="w-full p-2 border rounded-lg"
                />
              </div>

              <div>
                <label className="font-bold text-gray-700 block mb-1">Lot Notu</label>
                <input
                  type="text"
                  placeholder="İsteğe bağlı not..."
                  value={newLotNotes}
                  onChange={(e) => setNewLotNotes(e.target.value)}
                  className="w-full p-2 border rounded-lg"
                />
              </div>

              <div className="flex justify-end gap-2 pt-2 border-t">
                <button
                  type="button"
                  onClick={() => setIsLotModalOpen(false)}
                  className="px-4 py-2 border rounded-lg text-gray-700 hover:bg-gray-50"
                >
                  İptal
                </button>
                <button
                  type="submit"
                  disabled={submitting}
                  className="px-4 py-2 bg-sky-600 hover:bg-sky-700 text-white rounded-lg font-bold"
                >
                  {submitting ? 'Oluşturuluyor...' : 'Lotu Oluştur'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};

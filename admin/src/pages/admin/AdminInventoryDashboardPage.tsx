import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Package,
  AlertTriangle,
  Clock,
  Plus,
  RefreshCw,
  Search,
  TrendingDown,
  Trash2,
} from 'lucide-react';

import { inventoryApi } from '../../lib/api/inventoryApi';
import {
  InventoryItem,
  InventorySummary,
  InventoryCategory,
  InventoryUnit,
} from '../../types/inventory';
import { Badge } from '../../components/ui/Badge';
import { Spinner } from '../../components/ui/Spinner';

export const AdminInventoryDashboardPage: React.FC = () => {
  const navigate = useNavigate();
  const [summary, setSummary] = useState<InventorySummary | null>(null);
  const [items, setItems] = useState<InventoryItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Filters & Search
  const [searchTerm, setSearchTerm] = useState('');
  const [selectedCategory, setSelectedCategory] = useState<InventoryCategory | ''>('');
  const [activeTab, setActiveTab] = useState<'items' | 'movements'>('items');

  // New Item Modal
  const [isItemModalOpen, setIsItemModalOpen] = useState(false);
  const [newItemName, setNewItemName] = useState('');
  const [newItemSku, setNewItemSku] = useState('');
  const [newItemCategory, setNewItemCategory] = useState<InventoryCategory>('OTHER');
  const [newItemUnit, setNewItemUnit] = useState<InventoryUnit>('PIECE');
  const [newItemMinStock, setNewItemMinStock] = useState<string>('');
  const [newItemTracksLot, setNewItemTracksLot] = useState(false);
  const [newItemTracksExp, setNewItemTracksExp] = useState(false);
  const [newItemNotes, setNewItemNotes] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const fetchData = async () => {
    setError(null);
    try {
      const [sumData, itemData] = await Promise.all([
        inventoryApi.getSummary(),
        inventoryApi.getItems({
          category: selectedCategory || undefined,
          search: searchTerm || undefined,
        }),
      ]);
      setSummary(sumData);
      setItems(itemData);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Stok ve envanter verileri yüklenemedi.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, [selectedCategory]);

  const handleSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    fetchData();
  };

  const handleCreateItem = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newItemName.trim()) return;

    setSubmitting(true);
    try {
      await inventoryApi.createItem({
        name: newItemName.trim(),
        sku: newItemSku.trim() || undefined,
        category: newItemCategory,
        unit: newItemUnit,
        minimum_stock_level: newItemMinStock ? Number(newItemMinStock) : undefined,
        tracks_lot: newItemTracksLot,
        tracks_expiration: newItemTracksExp,
        notes: newItemNotes.trim() || undefined,
      });
      setIsItemModalOpen(false);
      // Reset form
      setNewItemName('');
      setNewItemSku('');
      setNewItemCategory('OTHER');
      setNewItemUnit('PIECE');
      setNewItemMinStock('');
      setNewItemTracksLot(false);
      setNewItemTracksExp(false);
      setNewItemNotes('');
      await fetchData();
    } catch (err: any) {
      alert(err.response?.data?.detail || 'Stok kalemi oluşturulamadı.');
    } finally {
      setSubmitting(false);
    }
  };

  if (loading && !summary) {
    return (
      <div className="flex items-center justify-center min-h-[400px]">
        <Spinner size="lg" />
      </div>
    );
  }

  const categoryOptions: { label: string; value: InventoryCategory }[] = [
    { label: 'Anestezi', value: 'ANESTHETIC' },
    { label: 'Kompozit / Dolgu', value: 'COMPOSITE' },
    { label: 'Bonding / Adhezif', value: 'BONDING' },
    { label: 'Siman', value: 'CEMENT' },
    { label: 'İmplant Parçaları', value: 'IMPLANT_COMPONENT' },
    { label: 'Endodonti', value: 'ENDODONTIC' },
    { label: 'Tek Kullanımlık', value: 'DISPOSABLE' },
    { label: 'Kişisel Koruyucu (PPE)', value: 'PPE' },
    { label: 'Ölçü Maddeleri', value: 'IMPRESSION_MATERIAL' },
    { label: 'Profilaksi / Temizlik', value: 'PROPHY' },
    { label: 'Cerrahi Malzemeler', value: 'SURGICAL' },
    { label: 'Diğer', value: 'OTHER' },
  ];

  return (
    <div className="p-6 max-w-7xl mx-auto space-y-6">
      {/* Header & Main Actions */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 flex items-center gap-2">
            <Package className="w-7 h-7 text-sky-600" />
            Stok & Malzeme Envanteri
          </h1>
          <p className="text-sm text-gray-500 mt-1">
            Klinik malzeme stok seviyelerini, lot/son kullanma tarihlerini ve stok hareket geçmişini takip edin.
          </p>
        </div>

        <div className="flex items-center gap-3">
          <button
            onClick={() => fetchData()}
            className="flex items-center gap-1.5 px-3.5 py-2 bg-white border border-gray-300 rounded-lg text-sm font-medium text-gray-700 hover:bg-gray-50 shadow-sm transition-colors"
          >
            <RefreshCw className="w-4 h-4 text-gray-500" /> Yenile
          </button>

          <button
            onClick={() => setIsItemModalOpen(true)}
            className="flex items-center gap-2 px-4 py-2 bg-sky-600 hover:bg-sky-700 text-white rounded-lg text-sm font-bold shadow-md transition-all"
          >
            <Plus className="w-4 h-4" /> Yeni Malzeme Ekle
          </button>
        </div>
      </div>

      {error && (
        <div className="p-4 bg-red-50 border border-red-200 text-red-700 rounded-xl text-sm">
          {error}
        </div>
      )}

      {/* KPI Cards Grid */}
      {summary && (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
          <div className="bg-white p-4 rounded-xl border border-gray-200 shadow-sm space-y-1">
            <div className="text-xs font-semibold text-gray-500 uppercase tracking-wider">Aktif Malzemeler</div>
            <div className="text-2xl font-bold text-gray-900">{summary.total_active_items}</div>
            <div className="text-xs text-gray-400">Kayıtlı toplam çeşit</div>
          </div>

          <div className="bg-white p-4 rounded-xl border border-amber-200 shadow-sm space-y-1 bg-amber-50/30">
            <div className="text-xs font-semibold text-amber-700 uppercase tracking-wider flex items-center gap-1">
              <TrendingDown className="w-4 h-4" /> Stok Az
            </div>
            <div className="text-2xl font-bold text-amber-900">{summary.low_stock_count}</div>
            <div className="text-xs text-amber-600">Minimum seviyede</div>
          </div>

          <div className="bg-white p-4 rounded-xl border border-red-200 shadow-sm space-y-1 bg-red-50/30">
            <div className="text-xs font-semibold text-red-700 uppercase tracking-wider flex items-center gap-1">
              <AlertTriangle className="w-4 h-4" /> Stok Tükendi
            </div>
            <div className="text-2xl font-bold text-red-900">{summary.out_of_stock_count}</div>
            <div className="text-xs text-red-600">Sıfır bakiye</div>
          </div>

          <div className="bg-white p-4 rounded-xl border border-orange-200 shadow-sm space-y-1 bg-orange-50/30">
            <div className="text-xs font-semibold text-orange-700 uppercase tracking-wider flex items-center gap-1">
              <Clock className="w-4 h-4" /> Yakında SKT (30 Gün)
            </div>
            <div className="text-2xl font-bold text-orange-900">{summary.expiring_within_30_days_count}</div>
            <div className="text-xs text-orange-600">Son 30 gün kalan lotlar</div>
          </div>

          <div className="bg-white p-4 rounded-xl border border-rose-300 shadow-sm space-y-1 bg-rose-50/50">
            <div className="text-xs font-semibold text-rose-800 uppercase tracking-wider flex items-center gap-1">
              <Trash2 className="w-4 h-4" /> Süresi Dolmuş
            </div>
            <div className="text-2xl font-bold text-rose-900">{summary.expired_lots_count}</div>
            <div className="text-xs text-rose-700">Tarihi geçmiş lotlar</div>
          </div>
        </div>
      )}

      {/* Tabs & Search Filter Bar */}
      <div className="bg-white p-4 rounded-xl border border-gray-200 shadow-sm space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b pb-3 border-gray-100">
          <div className="flex gap-4">
            <button
              onClick={() => setActiveTab('items')}
              className={`pb-2 text-sm font-semibold border-b-2 transition-colors ${
                activeTab === 'items'
                  ? 'border-sky-600 text-sky-700'
                  : 'border-transparent text-gray-500 hover:text-gray-700'
              }`}
            >
              Malzeme Listesi ({items.length})
            </button>
            <button
              onClick={() => setActiveTab('movements')}
              className={`pb-2 text-sm font-semibold border-b-2 transition-colors ${
                activeTab === 'movements'
                  ? 'border-sky-600 text-sky-700'
                  : 'border-transparent text-gray-500 hover:text-gray-700'
              }`}
            >
              Son Stok Hareketleri
            </button>
          </div>

          {activeTab === 'items' && (
            <form onSubmit={handleSearchSubmit} className="flex items-center gap-2">
              <div className="relative">
                <Search className="w-4 h-4 text-gray-400 absolute left-3 top-1/2 -translate-y-1/2" />
                <input
                  type="text"
                  placeholder="Malzeme adı veya SKU ara..."
                  value={searchTerm}
                  onChange={(e) => setSearchTerm(e.target.value)}
                  className="pl-9 pr-3 py-1.5 bg-gray-50 border border-gray-300 rounded-lg text-xs w-64 focus:bg-white focus:outline-none focus:ring-2 focus:ring-sky-500"
                />
              </div>

              <select
                value={selectedCategory}
                onChange={(e) => setSelectedCategory(e.target.value as InventoryCategory | '')}
                className="py-1.5 px-3 bg-gray-50 border border-gray-300 rounded-lg text-xs focus:bg-white focus:outline-none"
              >
                <option value="">Tüm Kategoriler</option>
                {categoryOptions.map((c) => (
                  <option key={c.value} value={c.value}>
                    {c.label}
                  </option>
                ))}
              </select>

              <button
                type="submit"
                className="px-3 py-1.5 bg-gray-100 hover:bg-gray-200 text-gray-700 rounded-lg text-xs font-semibold"
              >
                Filtrele
              </button>
            </form>
          )}
        </div>

        {/* Tab 1: Item Table */}
        {activeTab === 'items' && (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs text-gray-600">
              <thead className="bg-gray-50 text-gray-700 font-semibold border-b">
                <tr>
                  <th className="py-3 px-4">Malzeme Adı & SKU</th>
                  <th className="py-3 px-4">Kategori</th>
                  <th className="py-3 px-4">Mevcut Stok</th>
                  <th className="py-3 px-4">Birim</th>
                  <th className="py-3 px-4">Min. Stok</th>
                  <th className="py-3 px-4">Durum</th>
                  <th className="py-3 px-4">Takipler</th>
                  <th className="py-3 px-4 text-right">İşlem</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {items.map((item) => {
                  const isOut = item.current_stock <= 0;
                  const isLow =
                    !isOut &&
                    item.minimum_stock_level !== null &&
                    item.minimum_stock_level !== undefined &&
                    item.current_stock <= item.minimum_stock_level;

                  return (
                    <tr
                      key={item.id}
                      onClick={() => navigate(`/admin/inventory/items/${item.id}`)}
                      className="hover:bg-sky-50/50 cursor-pointer transition-colors"
                    >
                      <td className="py-3 px-4 font-bold text-gray-900">
                        <div>{item.name}</div>
                        {item.sku && <div className="text-[11px] font-normal text-gray-400">SKU: {item.sku}</div>}
                      </td>
                      <td className="py-3 px-4">
                        <span className="px-2 py-0.5 bg-gray-100 text-gray-700 rounded font-medium text-[11px]">
                          {item.category}
                        </span>
                      </td>
                      <td className="py-3 px-4 font-extrabold text-sm text-gray-900">
                        <span className={isOut ? 'text-red-600' : isLow ? 'text-amber-600' : 'text-emerald-700'}>
                          {item.current_stock}
                        </span>
                      </td>
                      <td className="py-3 px-4">{item.unit}</td>
                      <td className="py-3 px-4 font-medium text-gray-500">
                        {item.minimum_stock_level !== null ? item.minimum_stock_level : '-'}
                      </td>
                      <td className="py-3 px-4">
                        {isOut ? (
                          <Badge variant="danger">Stok Tükendi</Badge>
                        ) : isLow ? (
                          <Badge variant="warning">Stok Az</Badge>
                        ) : (
                          <Badge variant="success">Yeterli</Badge>
                        )}
                      </td>
                      <td className="py-3 px-4 space-x-1">
                        {item.tracks_lot && (
                          <span className="px-1.5 py-0.5 bg-blue-50 text-blue-700 rounded text-[10px] font-semibold border border-blue-200">
                            LOT
                          </span>
                        )}
                        {item.tracks_expiration && (
                          <span className="px-1.5 py-0.5 bg-purple-50 text-purple-700 rounded text-[10px] font-semibold border border-purple-200">
                            SKT
                          </span>
                        )}
                      </td>
                      <td className="py-3 px-4 text-right">
                        <span className="text-xs font-semibold text-sky-600 hover:underline">
                          Detay →
                        </span>
                      </td>
                    </tr>
                  );
                })}

                {items.length === 0 && (
                  <tr>
                    <td colSpan={8} className="py-8 text-center text-gray-400 italic">
                      Kayıtlı malzeme bulunamadı.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        )}

        {/* Tab 2: Recent Movements Ledger */}
        {activeTab === 'movements' && summary && (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs text-gray-600">
              <thead className="bg-gray-50 text-gray-700 font-semibold border-b">
                <tr>
                  <th className="py-3 px-4">Tarih</th>
                  <th className="py-3 px-4">Malzeme ID</th>
                  <th className="py-3 px-4">Hareket Türü</th>
                  <th className="py-3 px-4">Miktar</th>
                  <th className="py-3 px-4">Açıklama / Nedeni</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {summary.recent_movements.map((m) => (
                  <tr key={m.id}>
                    <td className="py-3 px-4 font-mono text-gray-500">
                      {new Date(m.created_at).toLocaleString('tr-TR')}
                    </td>
                    <td className="py-3 px-4 font-bold text-gray-900">
                      #{m.inventory_item_id} {m.inventory_item_name && `(${m.inventory_item_name})`}
                    </td>
                    <td className="py-3 px-4">
                      <span className={`px-2 py-0.5 rounded text-[11px] font-bold ${
                        m.movement_type === 'STOCK_IN' || m.movement_type === 'ADJUSTMENT_IN' || m.movement_type === 'RETURN'
                          ? 'bg-green-100 text-green-800'
                          : 'bg-red-100 text-red-800'
                      }`}>
                        {m.movement_type}
                      </span>
                    </td>
                    <td className="py-3 px-4 font-bold">
                      {m.quantity}
                    </td>
                    <td className="py-3 px-4 text-gray-700">{m.reason || '-'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* New Item Modal */}
      {isItemModalOpen && (
        <div className="fixed inset-0 bg-black/50 z-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl max-w-lg w-full p-6 space-y-4 shadow-xl">
            <div className="flex items-center justify-between border-b pb-3">
              <h3 className="font-bold text-lg text-gray-900 flex items-center gap-2">
                <Package className="w-5 h-5 text-sky-600" /> Yeni Stok Malzemesi Oluştur
              </h3>
              <button onClick={() => setIsItemModalOpen(false)} className="text-gray-400 hover:text-gray-600">✕</button>
            </div>

            <form onSubmit={handleCreateItem} className="space-y-4 text-xs">
              <div>
                <label className="font-bold text-gray-700 block mb-1">Malzeme Adı *</label>
                <input
                  type="text"
                  required
                  placeholder="Örn: Ultracain DS Anestezi"
                  value={newItemName}
                  onChange={(e) => setNewItemName(e.target.value)}
                  className="w-full p-2 border rounded-lg focus:ring-2 focus:ring-sky-500"
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="font-bold text-gray-700 block mb-1">SKU / Kod (İsteğe Bağlı)</label>
                  <input
                    type="text"
                    placeholder="ANEST-01"
                    value={newItemSku}
                    onChange={(e) => setNewItemSku(e.target.value)}
                    className="w-full p-2 border rounded-lg"
                  />
                </div>

                <div>
                  <label className="font-bold text-gray-700 block mb-1">Kategori *</label>
                  <select
                    value={newItemCategory}
                    onChange={(e) => setNewItemCategory(e.target.value as InventoryCategory)}
                    className="w-full p-2 border rounded-lg"
                  >
                    {categoryOptions.map((c) => (
                      <option key={c.value} value={c.value}>{c.label}</option>
                    ))}
                  </select>
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="font-bold text-gray-700 block mb-1">Birim *</label>
                  <select
                    value={newItemUnit}
                    onChange={(e) => setNewItemUnit(e.target.value as InventoryUnit)}
                    className="w-full p-2 border rounded-lg"
                  >
                    <option value="PIECE">ADET (PIECE)</option>
                    <option value="BOX">KUTU (BOX)</option>
                    <option value="PACK">PAKET (PACK)</option>
                    <option value="CARTRIDGE">AMPÜL/KARTUŞ (CARTRIDGE)</option>
                    <option value="SYRINGE">ŞIRINGA (SYRINGE)</option>
                    <option value="BOTTLE">ŞİŞE (BOTTLE)</option>
                    <option value="ML">ML</option>
                    <option value="GRAM">GRAM</option>
                    <option value="SET">SET</option>
                    <option value="OTHER">DİĞER</option>
                  </select>
                </div>

                <div>
                  <label className="font-bold text-gray-700 block mb-1">Minimum Stok Uyarısı</label>
                  <input
                    type="number"
                    min="0"
                    step="any"
                    placeholder="Örn: 10"
                    value={newItemMinStock}
                    onChange={(e) => setNewItemMinStock(e.target.value)}
                    className="w-full p-2 border rounded-lg"
                  />
                </div>
              </div>

              {/* Tracking checkboxes */}
              <div className="p-3 bg-gray-50 border border-gray-200 rounded-xl space-y-2">
                <label className="flex items-center gap-2 cursor-pointer font-semibold text-gray-800">
                  <input
                    type="checkbox"
                    checked={newItemTracksLot}
                    onChange={(e) => setNewItemTracksLot(e.target.checked)}
                    className="rounded text-sky-600"
                  />
                  <span>Lot / Parti Takibi Yapılsın</span>
                </label>
                <label className="flex items-center gap-2 cursor-pointer font-semibold text-gray-800">
                  <input
                    type="checkbox"
                    checked={newItemTracksExp}
                    onChange={(e) => setNewItemTracksExp(e.target.checked)}
                    className="rounded text-sky-600"
                  />
                  <span>Son Kullanma Tarihi Takibi Yapılsın (Zorunlu SKT)</span>
                </label>
              </div>

              <div>
                <label className="font-bold text-gray-700 block mb-1">Notlar</label>
                <textarea
                  rows={2}
                  value={newItemNotes}
                  onChange={(e) => setNewItemNotes(e.target.value)}
                  className="w-full p-2 border rounded-lg"
                />
              </div>

              <div className="flex justify-end gap-2 pt-2 border-t">
                <button
                  type="button"
                  onClick={() => setIsItemModalOpen(false)}
                  className="px-4 py-2 border rounded-lg text-gray-700 hover:bg-gray-50"
                >
                  İptal
                </button>
                <button
                  type="submit"
                  disabled={submitting}
                  className="px-4 py-2 bg-sky-600 hover:bg-sky-700 text-white rounded-lg font-bold"
                >
                  {submitting ? 'Kaydediliyor...' : 'Kaydet'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};

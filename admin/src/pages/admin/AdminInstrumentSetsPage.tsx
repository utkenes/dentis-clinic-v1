import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Layers,
  Plus,
  RefreshCw,
  Search,
  Edit2,
  ArrowLeft,
} from 'lucide-react';

import { sterilizationApi } from '../../lib/api/sterilizationApi';
import { InstrumentSet, InstrumentSetStatus } from '../../types/inventory';
import { Badge } from '../../components/ui/Badge';
import { Spinner } from '../../components/ui/Spinner';

export const AdminInstrumentSetsPage: React.FC = () => {
  const navigate = useNavigate();
  const [sets, setSets] = useState<InstrumentSet[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Filters
  const [searchTerm, setSearchTerm] = useState('');
  const [selectedStatus, setSelectedStatus] = useState<InstrumentSetStatus | ''>('');

  // Modals
  const [isCreateModalOpen, setIsCreateModalOpen] = useState(false);
  const [setName, setSetName] = useState('');
  const [setCode, setSetCode] = useState('');
  const [setType, setSetType] = useState('');
  const [setNotes, setSetNotes] = useState('');
  const [submitting, setSubmitting] = useState(false);

  // Edit Modal
  const [editingSet, setEditingSet] = useState<InstrumentSet | null>(null);
  const [editStatus, setEditStatus] = useState<InstrumentSetStatus>('AWAITING_STERILIZATION');
  const [editNotes, setEditNotes] = useState('');

  const fetchSets = async () => {
    setError(null);
    try {
      const data = await sterilizationApi.getInstrumentSets({
        status: selectedStatus || undefined,
        search: searchTerm || undefined,
      });
      setSets(data);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Alet setleri yüklenemedi.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchSets();
  }, [selectedStatus]);

  const handleSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    fetchSets();
  };

  const handleCreateSet = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!setName.trim() || !setCode.trim()) return;

    setSubmitting(true);
    try {
      await sterilizationApi.createInstrumentSet({
        name: setName.trim(),
        code: setCode.trim(),
        set_type: setType.trim() || undefined,
        notes: setNotes.trim() || undefined,
      });
      setIsCreateModalOpen(false);
      setSetName('');
      setSetCode('');
      setSetType('');
      setSetNotes('');
      await fetchSets();
    } catch (err: any) {
      alert(err.response?.data?.detail || 'Alet seti oluşturulamadı.');
    } finally {
      setSubmitting(false);
    }
  };

  const handleUpdateSetStatus = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!editingSet) return;

    setSubmitting(true);
    try {
      await sterilizationApi.updateInstrumentSet(editingSet.id, {
        status: editStatus,
        notes: editNotes.trim() || undefined,
      });
      setEditingSet(null);
      await fetchSets();
    } catch (err: any) {
      alert(err.response?.data?.detail || 'Set güncellenemedi.');
    } finally {
      setSubmitting(false);
    }
  };

  if (loading && sets.length === 0) {
    return (
      <div className="flex items-center justify-center min-h-[400px]">
        <Spinner size="lg" />
      </div>
    );
  }

  const statusBadgeMap: Record<InstrumentSetStatus, { variant: 'success' | 'warning' | 'danger' | 'info' | 'default'; label: string }> = {
    STERILE_READY: { variant: 'success', label: 'Steril & Hazır' },
    IN_USE: { variant: 'info', label: 'Hastada Kullanımda' },
    USED_DIRTY: { variant: 'warning', label: 'Kullanıldı / Kirli' },
    AWAITING_STERILIZATION: { variant: 'warning', label: 'Sterilizasyon Bekliyor' },
    STERILIZING: { variant: 'danger', label: 'Sterilize Ediliyor' },
    OUT_OF_SERVICE: { variant: 'default', label: 'Servis Dışı' },
  };

  return (
    <div className="p-6 max-w-7xl mx-auto space-y-6">
      {/* Top Bar */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <button
            onClick={() => navigate('/admin/sterilization')}
            className="p-2 text-gray-500 hover:text-gray-900 hover:bg-gray-100 rounded-lg transition-colors"
          >
            <ArrowLeft className="w-5 h-5" />
          </button>
          <div>
            <h1 className="text-2xl font-bold text-gray-900 flex items-center gap-2">
              <Layers className="w-7 h-7 text-sky-600" />
              Klinik Alet Setleri Kataloğu
            </h1>
            <p className="text-sm text-gray-500 mt-1">
              Muayene, Cerrahi, Endodonti ve Periodontoloji alet setlerini tanımlayın ve durumlarını güncelleyin.
            </p>
          </div>
        </div>

        <div className="flex items-center gap-3">
          <button
            onClick={() => fetchSets()}
            className="flex items-center gap-1.5 px-3.5 py-2 bg-white border border-gray-300 rounded-lg text-sm font-medium text-gray-700 hover:bg-gray-50 shadow-sm transition-colors"
          >
            <RefreshCw className="w-4 h-4 text-gray-500" /> Yenile
          </button>

          <button
            onClick={() => {
              setSetCode(`SET-${Math.floor(100 + Math.random() * 900)}`);
              setIsCreateModalOpen(true);
            }}
            className="flex items-center gap-2 px-4 py-2 bg-sky-600 hover:bg-sky-700 text-white rounded-lg text-sm font-bold shadow-md transition-all"
          >
            <Plus className="w-4 h-4" /> Yeni Alet Seti Tanımla
          </button>
        </div>
      </div>

      {error && (
        <div className="p-4 bg-red-50 border border-red-200 text-red-700 rounded-xl text-sm">
          {error}
        </div>
      )}

      {/* Filter Bar & Table */}
      <div className="bg-white p-4 rounded-xl border border-gray-200 shadow-sm space-y-4">
        <form onSubmit={handleSearchSubmit} className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b pb-3">
          <div className="flex items-center gap-2">
            <div className="relative">
              <Search className="w-4 h-4 text-gray-400 absolute left-3 top-1/2 -translate-y-1/2" />
              <input
                type="text"
                placeholder="Set adı veya kod ara..."
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                className="pl-9 pr-3 py-1.5 bg-gray-50 border border-gray-300 rounded-lg text-xs w-64 focus:bg-white focus:outline-none focus:ring-2 focus:ring-sky-500"
              />
            </div>

            <select
              value={selectedStatus}
              onChange={(e) => setSelectedStatus(e.target.value as InstrumentSetStatus | '')}
              className="py-1.5 px-3 bg-gray-50 border border-gray-300 rounded-lg text-xs focus:bg-white focus:outline-none"
            >
              <option value="">Tüm Durumlar</option>
              <option value="STERILE_READY">Steril & Hazır</option>
              <option value="IN_USE">Hastada Kullanımda</option>
              <option value="USED_DIRTY">Kullanıldı / Kirli</option>
              <option value="AWAITING_STERILIZATION">Sterilizasyon Bekliyor</option>
              <option value="STERILIZING">Sterilize Ediliyor</option>
              <option value="OUT_OF_SERVICE">Servis Dışı</option>
            </select>

            <button type="submit" className="px-3 py-1.5 bg-gray-100 hover:bg-gray-200 text-gray-700 rounded-lg text-xs font-semibold">
              Filtrele
            </button>
          </div>

          <div className="text-xs text-gray-400 font-medium">
            Toplam {sets.length} kayıtlı alet seti
          </div>
        </form>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs text-gray-600">
            <thead className="bg-gray-50 text-gray-700 font-semibold border-b">
              <tr>
                <th className="py-3 px-4">Set Kodu</th>
                <th className="py-3 px-4">Set Adı</th>
                <th className="py-3 px-4">Set Türü</th>
                <th className="py-3 px-4">Durum</th>
                <th className="py-3 px-4">Notlar</th>
                <th className="py-3 px-4 text-right">İşlem</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {sets.map((setObj) => {
                const badgeInfo = statusBadgeMap[setObj.status] || { variant: 'default', label: setObj.status };
                return (
                  <tr key={setObj.id} className="hover:bg-gray-50/80 transition-colors">
                    <td className="py-3 px-4 font-mono font-bold text-gray-900">{setObj.code}</td>
                    <td className="py-3 px-4 font-bold text-gray-900">{setObj.name}</td>
                    <td className="py-3 px-4">
                      <span className="px-2 py-0.5 bg-gray-100 text-gray-700 rounded font-medium text-[11px]">
                        {setObj.set_type || 'Genel'}
                      </span>
                    </td>
                    <td className="py-3 px-4">
                      <Badge variant={badgeInfo.variant}>{badgeInfo.label}</Badge>
                    </td>
                    <td className="py-3 px-4 text-gray-500">{setObj.notes || '-'}</td>
                    <td className="py-3 px-4 text-right">
                      <button
                        onClick={() => {
                          setEditingSet(setObj);
                          setEditStatus(setObj.status);
                          setEditNotes(setObj.notes || '');
                        }}
                        className="px-2.5 py-1 bg-gray-100 hover:bg-gray-200 text-gray-700 rounded text-xs font-semibold flex items-center gap-1 ml-auto"
                      >
                        <Edit2 className="w-3.5 h-3.5" /> Düzenle / Durum
                      </button>
                    </td>
                  </tr>
                );
              })}

              {sets.length === 0 && (
                <tr>
                  <td colSpan={6} className="py-8 text-center text-gray-400 italic">
                    Kayıtlı alet seti bulunamadı.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* New Set Modal */}
      {isCreateModalOpen && (
        <div className="fixed inset-0 bg-black/50 z-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl max-w-md w-full p-6 space-y-4 shadow-xl">
            <div className="flex items-center justify-between border-b pb-3">
              <h3 className="font-bold text-base text-gray-900 flex items-center gap-2">
                <Layers className="w-5 h-5 text-sky-600" /> Yeni Alet Seti Tanımla
              </h3>
              <button onClick={() => setIsCreateModalOpen(false)} className="text-gray-400 hover:text-gray-600">✕</button>
            </div>

            <form onSubmit={handleCreateSet} className="space-y-4 text-xs">
              <div>
                <label className="font-bold text-gray-700 block mb-1">Set Kodu *</label>
                <input
                  type="text"
                  required
                  placeholder="Örn: MUAYENE-05"
                  value={setCode}
                  onChange={(e) => setSetCode(e.target.value)}
                  className="w-full p-2 border rounded-lg focus:ring-2 focus:ring-sky-500 font-mono"
                />
              </div>

              <div>
                <label className="font-bold text-gray-700 block mb-1">Set Adı *</label>
                <input
                  type="text"
                  required
                  placeholder="Örn: Cerrahi İmplant Seti 03"
                  value={setName}
                  onChange={(e) => setSetName(e.target.value)}
                  className="w-full p-2 border rounded-lg focus:ring-2 focus:ring-sky-500"
                />
              </div>

              <div>
                <label className="font-bold text-gray-700 block mb-1">Set Türü</label>
                <input
                  type="text"
                  placeholder="Örn: Cerrahi, Muayene, Endodonti"
                  value={setType}
                  onChange={(e) => setSetType(e.target.value)}
                  className="w-full p-2 border rounded-lg"
                />
              </div>

              <div>
                <label className="font-bold text-gray-700 block mb-1">Notlar</label>
                <textarea
                  rows={2}
                  placeholder="Set içeriği veya açıklama..."
                  value={setNotes}
                  onChange={(e) => setSetNotes(e.target.value)}
                  className="w-full p-2 border rounded-lg"
                />
              </div>

              <div className="flex justify-end gap-2 pt-2 border-t">
                <button
                  type="button"
                  onClick={() => setIsCreateModalOpen(false)}
                  className="px-4 py-2 border rounded-lg text-gray-700 hover:bg-gray-50"
                >
                  İptal
                </button>
                <button
                  type="submit"
                  disabled={submitting}
                  className="px-4 py-2 bg-sky-600 hover:bg-sky-700 text-white rounded-lg font-bold"
                >
                  {submitting ? 'Oluşturuluyor...' : 'Seti Kaydet'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Edit Status Modal */}
      {editingSet && (
        <div className="fixed inset-0 bg-black/50 z-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl max-w-md w-full p-6 space-y-4 shadow-xl">
            <div className="flex items-center justify-between border-b pb-3">
              <h3 className="font-bold text-base text-gray-900">
                Set Durumu Güncelle ({editingSet.name})
              </h3>
              <button onClick={() => setEditingSet(null)} className="text-gray-400 hover:text-gray-600">✕</button>
            </div>

            <form onSubmit={handleUpdateSetStatus} className="space-y-4 text-xs">
              <div>
                <label className="font-bold text-gray-700 block mb-1">Yeni Durum *</label>
                <select
                  value={editStatus}
                  onChange={(e) => setEditStatus(e.target.value as InstrumentSetStatus)}
                  className="w-full p-2 border rounded-lg"
                >
                  <option value="STERILE_READY">STERILE_READY (Steril & Hazır)</option>
                  <option value="USED_DIRTY">USED_DIRTY (Kullanıldı / Kirli)</option>
                  <option value="AWAITING_STERILIZATION">AWAITING_STERILIZATION (Sterilizasyon Bekliyor)</option>
                  <option value="STERILIZING">STERILIZING (Sterilize Ediliyor)</option>
                  <option value="OUT_OF_SERVICE">OUT_OF_SERVICE (Servis Dışı)</option>
                </select>
                {editingSet.status === 'IN_USE' && editStatus === 'OUT_OF_SERVICE' && (
                  <p className="text-[11px] text-red-600 mt-1 font-semibold">
                    Uyarı: Aktif hasta kullanımında olan set servis dışına alınamaz.
                  </p>
                )}
              </div>

              <div>
                <label className="font-bold text-gray-700 block mb-1">Güncelleme Notu</label>
                <textarea
                  rows={2}
                  value={editNotes}
                  onChange={(e) => setEditNotes(e.target.value)}
                  className="w-full p-2 border rounded-lg"
                />
              </div>

              <div className="flex justify-end gap-2 pt-2 border-t">
                <button
                  type="button"
                  onClick={() => setEditingSet(null)}
                  className="px-4 py-2 border rounded-lg text-gray-700 hover:bg-gray-50"
                >
                  İptal
                </button>
                <button
                  type="submit"
                  disabled={submitting}
                  className="px-4 py-2 bg-sky-600 hover:bg-sky-700 text-white rounded-lg font-bold"
                >
                  {submitting ? 'Güncelleniyor...' : 'Güncelle'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};

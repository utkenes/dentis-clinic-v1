import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Flame,
  CheckCircle2,
  Clock,
  AlertTriangle,
  Play,
  XCircle,
  Plus,
  RefreshCw,
  Layers,
  Wrench,
  ShieldCheck,
  RotateCcw,
} from 'lucide-react';
import { sterilizationApi } from '../../lib/api/sterilizationApi';
import {
  SterilizationSummary,
  SterilizationCycle,
  InstrumentSet,
} from '../../types/inventory';

import { Badge } from '../../components/ui/Badge';
import { Spinner } from '../../components/ui/Spinner';

export const AdminSterilizationDashboardPage: React.FC = () => {
  const navigate = useNavigate();
  const [summary, setSummary] = useState<SterilizationSummary | null>(null);
  const [cycles, setCycles] = useState<SterilizationCycle[]>([]);
  const [sets, setSets] = useState<InstrumentSet[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // New Cycle Modal
  const [isCycleModalOpen, setIsCycleModalOpen] = useState(false);
  const [newCycleCode, setNewCycleCode] = useState('');
  const [newDeviceName, setNewDeviceName] = useState('Autoclave Tuttnauer 3870E');
  const [newCycleNotes, setNewCycleNotes] = useState('');
  const [selectedSetIds, setSelectedSetIds] = useState<number[]>([]);
  const [submitting, setSubmitting] = useState(false);

  // Add Set to Cycle Modal
  const [addSetModalCycleId, setAddSetModalCycleId] = useState<number | null>(null);
  const [setToAddId, setSetToAddId] = useState<number | undefined>();

  const fetchData = async () => {
    setError(null);
    try {
      const [sumData, cycData, setData] = await Promise.all([
        sterilizationApi.getSummary(),
        sterilizationApi.getCycles(),
        sterilizationApi.getInstrumentSets(),
      ]);
      setSummary(sumData);
      setCycles(cycData);
      setSets(setData);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Sterilizasyon verileri yüklenemedi.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, []);

  const handleCreateCycle = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newCycleCode.trim()) return;

    setSubmitting(true);
    try {
      await sterilizationApi.createCycle({
        cycle_code: newCycleCode.trim(),
        device_name: newDeviceName.trim() || undefined,
        instrument_set_ids: selectedSetIds,
        notes: newCycleNotes.trim() || undefined,
      });
      setIsCycleModalOpen(false);
      setNewCycleCode('');
      setNewCycleNotes('');
      setSelectedSetIds([]);
      await fetchData();
    } catch (err: any) {
      alert(err.response?.data?.detail || 'Sterilizasyon döngüsü oluşturulamadı.');
    } finally {
      setSubmitting(false);
    }
  };

  const handleStartCycle = async (cycleId: number) => {
    try {
      await sterilizationApi.startCycle(cycleId);
      await fetchData();
    } catch (err: any) {
      alert(err.response?.data?.detail || 'Döngü başlatılamadı.');
    }
  };

  const handleCompleteCycle = async (cycleId: number) => {
    try {
      await sterilizationApi.completeCycle(cycleId);
      await fetchData();
    } catch (err: any) {
      alert(err.response?.data?.detail || 'Döngü tamamlanamadı.');
    }
  };

  const handleFailCycle = async (cycleId: number) => {
    if (!confirm('Döngüyü BAŞARISIZ (FAILED) olarak işaretlemek istediğinize emin misiniz? İçindeki tüm alet setleri tekrar sterilizasyon bekler duruma dönecektir.')) return;
    try {
      await sterilizationApi.failCycle(cycleId);
      await fetchData();
    } catch (err: any) {
      alert(err.response?.data?.detail || 'İşlem başarısız.');
    }
  };

  const handleAddSetToCycle = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!addSetModalCycleId || !setToAddId) return;

    try {
      await sterilizationApi.addSetToCycle(addSetModalCycleId, setToAddId);
      setAddSetModalCycleId(null);
      setSetToAddId(undefined);
      await fetchData();
    } catch (err: any) {
      alert(err.response?.data?.detail || 'Set döngüye eklenemedi.');
    }
  };

  const handleRemoveSetFromCycle = async (cycleId: number, setId: number) => {
    try {
      await sterilizationApi.removeSetFromCycle(cycleId, setId);
      await fetchData();
    } catch (err: any) {
      alert(err.response?.data?.detail || 'Set çıkarılamadı.');
    }
  };

  if (loading && !summary) {
    return (
      <div className="flex items-center justify-center min-h-[400px]">
        <Spinner size="lg" />
      </div>
    );
  }

  // Eligible sets for new cycle (dirty or awaiting)
  const eligibleSets = sets.filter(
    (s) => s.status === 'USED_DIRTY' || s.status === 'AWAITING_STERILIZATION'
  );

  return (
    <div className="p-6 max-w-7xl mx-auto space-y-6">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 flex items-center gap-2">
            <Flame className="w-7 h-7 text-rose-600" />
            Sterilizasyon Operasyonları & Otoklav Takibi
          </h1>
          <p className="text-sm text-gray-500 mt-1">
            Yeniden kullanılabilir alet setlerinin hijyen yaşam döngüsünü ve otoklav sterilizasyon döngülerini yönetin.
          </p>
        </div>

        <div className="flex items-center gap-3">
          <button
            onClick={() => navigate('/admin/instrument-sets')}
            className="flex items-center gap-1.5 px-3.5 py-2 bg-white border border-gray-300 rounded-lg text-sm font-medium text-gray-700 hover:bg-gray-50 shadow-sm transition-colors"
          >
            <Layers className="w-4 h-4 text-gray-500" /> Alet Setleri
          </button>

          <button
            onClick={() => fetchData()}
            className="flex items-center gap-1.5 px-3.5 py-2 bg-white border border-gray-300 rounded-lg text-sm font-medium text-gray-700 hover:bg-gray-50 shadow-sm transition-colors"
          >
            <RefreshCw className="w-4 h-4 text-gray-500" /> Yenile
          </button>

          <button
            onClick={() => {
              setNewCycleCode(`CYC-${new Date().getFullYear()}-${Math.floor(100 + Math.random() * 900)}`);
              setIsCycleModalOpen(true);
            }}
            className="flex items-center gap-2 px-4 py-2 bg-rose-600 hover:bg-rose-700 text-white rounded-lg text-sm font-bold shadow-md transition-all"
          >
            <Plus className="w-4 h-4" /> Yeni Sterilizasyon Döngüsü
          </button>
        </div>
      </div>

      {error && (
        <div className="p-4 bg-red-50 border border-red-200 text-red-700 rounded-xl text-sm">
          {error}
        </div>
      )}

      {/* Status Breakdown Grid */}
      {summary && (
        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
          <div className="bg-emerald-50 border border-emerald-200 p-4 rounded-xl space-y-1">
            <div className="text-xs font-semibold text-emerald-800 uppercase flex items-center gap-1">
              <ShieldCheck className="w-4 h-4" /> Steril Hazır
            </div>
            <div className="text-2xl font-extrabold text-emerald-900">{summary.sterile_ready_count}</div>
            <div className="text-[11px] text-emerald-700">Kullanıma uygun</div>
          </div>

          <div className="bg-purple-50 border border-purple-200 p-4 rounded-xl space-y-1">
            <div className="text-xs font-semibold text-purple-800 uppercase flex items-center gap-1">
              <Clock className="w-4 h-4" /> Kullanımda
            </div>
            <div className="text-2xl font-extrabold text-purple-900">{summary.in_use_count}</div>
            <div className="text-[11px] text-purple-700">Hastada aktif</div>
          </div>

          <div className="bg-amber-50 border border-amber-200 p-4 rounded-xl space-y-1">
            <div className="text-xs font-semibold text-amber-800 uppercase flex items-center gap-1">
              <AlertTriangle className="w-4 h-4" /> Kirli (Used)
            </div>
            <div className="text-2xl font-extrabold text-amber-900">{summary.used_dirty_count}</div>
            <div className="text-[11px] text-amber-700">İşlem bitti</div>
          </div>

          <div className="bg-orange-50 border border-orange-200 p-4 rounded-xl space-y-1">
            <div className="text-xs font-semibold text-orange-800 uppercase flex items-center gap-1">
              <RotateCcw className="w-4 h-4" /> Sterilizasyon Bekleyen
            </div>
            <div className="text-2xl font-extrabold text-orange-900">{summary.awaiting_sterilization_count}</div>
            <div className="text-[11px] text-orange-700">Yıkama/Paketlemede</div>
          </div>

          <div className="bg-rose-50 border border-rose-300 p-4 rounded-xl space-y-1">
            <div className="text-xs font-semibold text-rose-800 uppercase flex items-center gap-1">
              <Flame className="w-4 h-4" /> Sterilize Ediliyor
            </div>
            <div className="text-2xl font-extrabold text-rose-900">{summary.sterilizing_count}</div>
            <div className="text-[11px] text-rose-700">Otoklavda çalışıyor</div>
          </div>

          <div className="bg-gray-100 border border-gray-300 p-4 rounded-xl space-y-1">
            <div className="text-xs font-semibold text-gray-700 uppercase flex items-center gap-1">
              <Wrench className="w-4 h-4 text-gray-500" /> Servis Dışı
            </div>
            <div className="text-2xl font-extrabold text-gray-900">{summary.out_of_service_count}</div>
            <div className="text-[11px] text-gray-500">Bakım / Arızalı</div>
          </div>
        </div>
      )}

      {/* Active Sterilization Cycles */}
      <div className="bg-white p-5 rounded-xl border border-gray-200 shadow-sm space-y-4">
        <h3 className="font-bold text-lg text-gray-900 border-b pb-3 flex items-center gap-2">
          <Flame className="w-5 h-5 text-rose-600" /> Sterilizasyon Döngüleri
        </h3>

        {cycles.length === 0 ? (
          <div className="text-center py-8 text-gray-400 text-sm italic">
            Henüz oluşturulmuş sterilizasyon döngüsü bulunmuyor.
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {cycles.map((cyc) => {
              const isPlanned = cyc.status === 'PLANNED';
              const isRunning = cyc.status === 'RUNNING';
              const isCompleted = cyc.status === 'COMPLETED';
              const isFailed = cyc.status === 'FAILED';

              return (
                <div
                  key={cyc.id}
                  className={`p-4 rounded-xl border space-y-3 transition-all ${
                    isRunning
                      ? 'bg-rose-50/50 border-rose-300 shadow-md'
                      : isCompleted
                      ? 'bg-emerald-50/30 border-emerald-200'
                      : isFailed
                      ? 'bg-red-50/50 border-red-300'
                      : 'bg-gray-50/70 border-gray-200'
                  }`}
                >
                  <div className="flex items-start justify-between">
                    <div>
                      <div className="font-extrabold text-base text-gray-900">{cyc.cycle_code}</div>
                      <div className="text-xs text-gray-500 font-medium">{cyc.device_name || 'Standart Otoklav'}</div>
                    </div>
                    <Badge variant={isRunning ? 'warning' : isCompleted ? 'success' : isFailed ? 'danger' : 'default'}>
                      {cyc.status}
                    </Badge>
                  </div>

                  {/* Contained Instrument Sets */}
                  <div className="space-y-1.5 pt-2 border-t border-gray-200/60 text-xs">
                    <div className="font-bold text-gray-700 flex items-center justify-between">
                      <span>Döngüdeki Alet Setleri ({cyc.items?.length || 0})</span>
                      {isPlanned && (
                        <button
                          onClick={() => {
                            setAddSetModalCycleId(cyc.id);
                            setSetToAddId(undefined);
                          }}
                          className="text-[11px] text-rose-700 hover:underline font-bold"
                        >
                          + Set Ekle
                        </button>
                      )}
                    </div>

                    {cyc.items && cyc.items.length > 0 ? (
                      <div className="space-y-1">
                        {cyc.items.map((it) => (
                          <div
                            key={it.id}
                            className="flex items-center justify-between p-2 bg-white rounded border border-gray-200 font-medium text-gray-800"
                          >
                            <span>
                              {it.instrument_set?.name || `Set #${it.instrument_set_id}`}{' '}
                              <span className="text-[10px] text-gray-400 font-mono">({it.instrument_set?.code})</span>
                            </span>
                            {isPlanned && (
                              <button
                                onClick={() => handleRemoveSetFromCycle(cyc.id, it.instrument_set_id)}
                                className="text-red-600 hover:text-red-800 text-[10px] font-bold"
                              >
                                Çıkar
                              </button>
                            )}
                          </div>
                        ))}
                      </div>
                    ) : (
                      <div className="text-gray-400 italic text-[11px]">Set eklenmedi.</div>
                    )}
                  </div>

                  {cyc.notes && (
                    <div className="text-xs text-gray-600 bg-white/80 p-2 rounded border border-gray-100">
                      <strong>Not:</strong> {cyc.notes}
                    </div>
                  )}

                  {/* Cycle State Actions */}
                  <div className="flex items-center gap-2 pt-2 border-t border-gray-200/60 justify-end">
                    {isPlanned && (
                      <button
                        onClick={() => handleStartCycle(cyc.id)}
                        disabled={!cyc.items || cyc.items.length === 0}
                        className="px-4 py-1.5 bg-rose-600 hover:bg-rose-700 text-white rounded-lg text-xs font-bold flex items-center gap-1 disabled:opacity-50"
                      >
                        <Play className="w-3.5 h-3.5 fill-current" /> Döngüyü Başlat
                      </button>
                    )}

                    {isRunning && (
                      <>
                        <button
                          onClick={() => handleFailCycle(cyc.id)}
                          className="px-3 py-1.5 bg-red-100 text-red-800 hover:bg-red-200 rounded-lg text-xs font-bold flex items-center gap-1"
                        >
                          <XCircle className="w-3.5 h-3.5" /> Hata / Başarısız
                        </button>
                        <button
                          onClick={() => handleCompleteCycle(cyc.id)}
                          className="px-4 py-1.5 bg-emerald-600 hover:bg-emerald-700 text-white rounded-lg text-xs font-bold flex items-center gap-1"
                        >
                          <CheckCircle2 className="w-3.5 h-3.5" /> Sterilizasyon Başarılı (Tamamla)
                        </button>
                      </>
                    )}
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>

      {/* New Cycle Modal */}
      {isCycleModalOpen && (
        <div className="fixed inset-0 bg-black/50 z-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl max-w-lg w-full p-6 space-y-4 shadow-xl">
            <div className="flex items-center justify-between border-b pb-3">
              <h3 className="font-bold text-base text-gray-900 flex items-center gap-2">
                <Flame className="w-5 h-5 text-rose-600" /> Yeni Sterilizasyon Döngüsü (PLANNED)
              </h3>
              <button onClick={() => setIsCycleModalOpen(false)} className="text-gray-400 hover:text-gray-600">✕</button>
            </div>

            <form onSubmit={handleCreateCycle} className="space-y-4 text-xs">
              <div>
                <label className="font-bold text-gray-700 block mb-1">Döngü Kodu *</label>
                <input
                  type="text"
                  required
                  value={newCycleCode}
                  onChange={(e) => setNewCycleCode(e.target.value)}
                  className="w-full p-2 border rounded-lg focus:ring-2 focus:ring-rose-500"
                />
              </div>

              <div>
                <label className="font-bold text-gray-700 block mb-1">Otoklav / Cihaz Adı</label>
                <input
                  type="text"
                  value={newDeviceName}
                  onChange={(e) => setNewDeviceName(e.target.value)}
                  className="w-full p-2 border rounded-lg"
                />
              </div>

              <div>
                <label className="font-bold text-gray-700 block mb-1">Eklenecek Kirli / Bekleyen Alet Setleri</label>
                {eligibleSets.length === 0 ? (
                  <div className="text-gray-400 italic p-2 bg-gray-50 border rounded-lg">
                    Sterilizasyon bekleyen kirli alet seti yok.
                  </div>
                ) : (
                  <div className="max-h-40 overflow-y-auto p-2 bg-gray-50 border rounded-lg space-y-1">
                    {eligibleSets.map((s) => {
                      const isChecked = selectedSetIds.includes(s.id);
                      return (
                        <label key={s.id} className="flex items-center gap-2 cursor-pointer font-medium p-1 hover:bg-white rounded">
                          <input
                            type="checkbox"
                            checked={isChecked}
                            onChange={(e) => {
                              if (e.target.checked) {
                                setSelectedSetIds((prev) => [...prev, s.id]);
                              } else {
                                setSelectedSetIds((prev) => prev.filter((id) => id !== s.id));
                              }
                            }}
                            className="rounded text-rose-600"
                          />
                          <span>{s.name} ({s.code}) - <Badge variant="warning">{s.status}</Badge></span>
                        </label>
                      );
                    })}
                  </div>
                )}
              </div>

              <div>
                <label className="font-bold text-gray-700 block mb-1">Döngü Notları / İndikatör Test Bilgisi</label>
                <textarea
                  rows={2}
                  placeholder="Örn: 134°C B Sınıfı döngü testi ok"
                  value={newCycleNotes}
                  onChange={(e) => setNewCycleNotes(e.target.value)}
                  className="w-full p-2 border rounded-lg"
                />
              </div>

              <div className="flex justify-end gap-2 pt-2 border-t">
                <button
                  type="button"
                  onClick={() => setIsCycleModalOpen(false)}
                  className="px-4 py-2 border rounded-lg text-gray-700 hover:bg-gray-50"
                >
                  İptal
                </button>
                <button
                  type="submit"
                  disabled={submitting}
                  className="px-4 py-2 bg-rose-600 hover:bg-rose-700 text-white rounded-lg font-bold"
                >
                  {submitting ? 'Oluşturuluyor...' : 'Döngüyü Oluştur'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Add Set to Cycle Modal */}
      {addSetModalCycleId && (
        <div className="fixed inset-0 bg-black/50 z-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl max-w-md w-full p-6 space-y-4 shadow-xl">
            <div className="flex items-center justify-between border-b pb-3">
              <h3 className="font-bold text-base text-gray-900">Döngüye Alet Seti Ekle</h3>
              <button onClick={() => setAddSetModalCycleId(null)} className="text-gray-400 hover:text-gray-600">✕</button>
            </div>

            <form onSubmit={handleAddSetToCycle} className="space-y-4 text-xs">
              <div>
                <label className="font-bold text-gray-700 block mb-1">Eklemek İstediğiniz Set Seçin *</label>
                <select
                  value={setToAddId || ''}
                  onChange={(e) => setSetToAddId(e.target.value ? Number(e.target.value) : undefined)}
                  className="w-full p-2 border rounded-lg"
                  required
                >
                  <option value="">-- Set Seçin --</option>
                  {eligibleSets.map((s) => (
                    <option key={s.id} value={s.id}>
                      {s.name} ({s.code}) - [{s.status}]
                    </option>
                  ))}
                </select>
              </div>

              <div className="flex justify-end gap-2 pt-2 border-t">
                <button
                  type="button"
                  onClick={() => setAddSetModalCycleId(null)}
                  className="px-4 py-2 border rounded-lg text-gray-700 hover:bg-gray-50"
                >
                  İptal
                </button>
                <button
                  type="submit"
                  className="px-4 py-2 bg-rose-600 hover:bg-rose-700 text-white rounded-lg font-bold"
                >
                  Ekle
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};

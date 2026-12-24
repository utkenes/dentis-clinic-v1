import React, { useState, useEffect } from 'react';
import {
  Activity,
  UserCheck,
  Clock,
  CheckCircle2,
  AlertTriangle,
  RefreshCw,
  Search,
  Armchair,
  XCircle,
  AlertCircle,
  Calendar,
} from 'lucide-react';
import { phase15Api } from '../../lib/api/phase15Api';
import {
  OperationsBoard,
  OperationalAppointment,
  TreatmentRoom,
} from '../../types/phase15';
import { Badge } from '../../components/ui/Badge';

export const AdminOperationsPage: React.FC = () => {
  const [board, setBoard] = useState<OperationsBoard | null>(null);
  const [rooms, setRooms] = useState<TreatmentRoom[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [searchQuery, setSearchQuery] = useState('');
  const [targetDate, setTargetDate] = useState<string>('');

  // Modals / Action States
  const [selectedApp, setSelectedApp] = useState<OperationalAppointment | null>(null);
  const [actionModalType, setActionModalType] = useState<
    'check_in' | 'waiting' | 'room' | 'no_show' | 'cancel' | null
  >(null);
  const [modalNote, setModalNote] = useState('');
  const [selectedRoomId, setSelectedRoomId] = useState<string>('');
  const [actionLoading, setActionLoading] = useState(false);
  const [actionError, setActionError] = useState<string | null>(null);

  const fetchData = async () => {
    setError(null);
    try {
      const [boardData, roomsData] = await Promise.all([
        phase15Api.getOperationsBoard(targetDate || undefined),
        phase15Api.getTreatmentRooms(false),
      ]);
      setBoard(boardData);
      setRooms(roomsData);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Operasyon panosu verileri yüklenemedi.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, [targetDate]);

  // 30 Seconds Polling Timer
  useEffect(() => {
    const timer = setInterval(() => {
      fetchData();
    }, 30000);
    return () => clearInterval(timer);
  }, [targetDate]);

  const handleOpenModal = (
    app: OperationalAppointment,
    type: 'check_in' | 'waiting' | 'room' | 'no_show' | 'cancel'
  ) => {
    setSelectedApp(app);
    setActionModalType(type);
    setModalNote('');
    setSelectedRoomId(app.treatment_room_id ? String(app.treatment_room_id) : '');
    setActionError(null);
  };

  const handleCloseModal = () => {
    setSelectedApp(null);
    setActionModalType(null);
    setModalNote('');
    setSelectedRoomId('');
    setActionError(null);
  };

  const handleExecuteAction = async () => {
    if (!selectedApp || !actionModalType) return;

    setActionLoading(true);
    setActionError(null);
    try {
      if (actionModalType === 'check_in') {
        await phase15Api.checkInPatient(selectedApp.id, modalNote || undefined);
      } else if (actionModalType === 'waiting') {
        await phase15Api.moveToWaiting(selectedApp.id, modalNote || undefined);
      } else if (actionModalType === 'room') {
        const roomIdNum = selectedRoomId ? parseInt(selectedRoomId, 10) : null;
        await phase15Api.assignTreatmentRoom(selectedApp.id, roomIdNum);
      } else if (actionModalType === 'no_show') {
        await phase15Api.markNoShow(selectedApp.id, modalNote || undefined);
      } else if (actionModalType === 'cancel') {
        await phase15Api.cancelAppointmentOp(selectedApp.id, modalNote || undefined);
      }

      handleCloseModal();
      await fetchData();
    } catch (err: any) {
      setActionError(err.response?.data?.detail || 'Operasyonel işlem başarısız oldu.');
    } finally {
      setActionLoading(false);
    }
  };

  const filterList = (list: OperationalAppointment[]) => {
    if (!searchQuery.trim()) return list;
    const q = searchQuery.toLowerCase();
    return list.filter((a) => {
      const pName = `${a.patient?.first_name || ''} ${a.patient?.last_name || ''}`.toLowerCase();
      const dName = `${a.doctor?.first_name || ''} ${a.doctor?.last_name || ''}`.toLowerCase();
      return pName.includes(q) || dName.includes(q);
    });
  };

  if (loading && !board) {
    return (
      <div className="flex items-center justify-center min-h-[400px]">
        <RefreshCw className="w-8 h-8 animate-spin text-blue-600" />
      </div>
    );
  }

  const summary = board?.summary;

  return (
    <div className="space-y-6">
      {/* Page Title & Controls */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 flex items-center gap-2">
            <Activity className="w-7 h-7 text-blue-600" />
            Canlı Klinik Operasyon Panosu
          </h1>
          <p className="text-gray-500 text-sm mt-1">
            Resepsiyon check-in, bekleme salonu ve koltuk operasyonlarını canlı takip edin.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <div className="flex items-center gap-2 bg-white px-3 py-1.5 border border-gray-300 rounded-lg text-sm">
            <Calendar className="w-4 h-4 text-gray-500" />
            <input
              type="date"
              className="text-gray-700 font-medium focus:outline-none"
              value={targetDate}
              onChange={(e) => setTargetDate(e.target.value)}
            />
            {targetDate && (
              <button
                onClick={() => setTargetDate('')}
                className="text-xs text-blue-600 hover:underline ml-1"
              >
                Bugün
              </button>
            )}
          </div>

          <button
            onClick={() => fetchData()}
            className="flex items-center gap-1.5 px-3.5 py-2 bg-white border border-gray-300 rounded-lg text-sm font-medium text-gray-700 hover:bg-gray-50 transition-colors shadow-sm"
          >
            <RefreshCw className="w-4 h-4 text-gray-500" />
            Yenile (30s)
          </button>
        </div>
      </div>

      {error && (
        <div className="p-4 bg-red-50 border border-red-200 rounded-lg text-red-700 text-sm flex items-center gap-2">
          <AlertCircle className="w-5 h-5 flex-shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* Summary KPI Cards */}
      {summary && (
        <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-7 gap-3">
          <div className="bg-white p-3.5 rounded-xl border border-gray-200 shadow-sm">
            <div className="text-xs font-semibold text-gray-500">Toplam Bugün</div>
            <div className="text-xl font-bold text-gray-900 mt-1">{summary.total_today}</div>
          </div>
          <div className="bg-blue-50 p-3.5 rounded-xl border border-blue-200 shadow-sm">
            <div className="text-xs font-semibold text-blue-700 flex items-center gap-1">
              <UserCheck className="w-3.5 h-3.5" /> Geldi (Check-In)
            </div>
            <div className="text-xl font-bold text-blue-900 mt-1">{summary.arrived_count}</div>
          </div>
          <div className="bg-amber-50 p-3.5 rounded-xl border border-amber-200 shadow-sm">
            <div className="text-xs font-semibold text-amber-700 flex items-center gap-1">
              <Clock className="w-3.5 h-3.5" /> Bekliyor
            </div>
            <div className="text-xl font-bold text-amber-900 mt-1">{summary.waiting_count}</div>
          </div>
          <div className="bg-purple-50 p-3.5 rounded-xl border border-purple-200 shadow-sm">
            <div className="text-xs font-semibold text-purple-700 flex items-center gap-1">
              <Armchair className="w-3.5 h-3.5" /> Koltukta / İşlemde
            </div>
            <div className="text-xl font-bold text-purple-900 mt-1">{summary.in_treatment_count}</div>
          </div>
          <div className="bg-green-50 p-3.5 rounded-xl border border-green-200 shadow-sm">
            <div className="text-xs font-semibold text-green-700 flex items-center gap-1">
              <CheckCircle2 className="w-3.5 h-3.5" /> Tamamlanan
            </div>
            <div className="text-xl font-bold text-green-900 mt-1">{summary.completed_count}</div>
          </div>
          <div className="bg-gray-50 p-3.5 rounded-xl border border-gray-200 shadow-sm">
            <div className="text-xs font-semibold text-gray-600 flex items-center gap-1">
              <XCircle className="w-3.5 h-3.5 text-gray-500" /> Gelmedi / İptal
            </div>
            <div className="text-xl font-bold text-gray-800 mt-1">
              {summary.no_show_count + summary.cancelled_count}
            </div>
          </div>
          <div className="bg-emerald-50 p-3.5 rounded-xl border border-emerald-200 shadow-sm">
            <div className="text-xs font-semibold text-emerald-700">Ort. Bekleme</div>
            <div className="text-xl font-bold text-emerald-900 mt-1">
              {summary.avg_waiting_time_minutes} <span className="text-xs font-normal">dk</span>
            </div>
          </div>
        </div>
      )}

      {/* Search Input */}
      <div className="relative max-w-md">
        <Search className="w-4 h-4 text-gray-400 absolute left-3 top-1/2 -translate-y-1/2" />
        <input
          type="text"
          placeholder="Hasta veya doktor adıyla canlı ara..."
          className="w-full pl-9 pr-4 py-2 bg-white border border-gray-300 rounded-lg text-sm focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
          value={searchQuery}
          onChange={(e) => setSearchQuery(e.target.value)}
        />
      </div>

      {/* Treatment Chair Occupancy Cards Section */}
      {rooms.length > 0 && board && (
        <div className="bg-white p-5 rounded-xl border border-gray-200 shadow-sm space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="text-base font-bold text-gray-900 flex items-center gap-2">
              <Armchair className="w-5 h-5 text-purple-600" />
              Koltuk / Tedavi Odası Canlı Doluluk Durumu
            </h2>
            <span className="text-xs text-gray-500 font-medium">
              {rooms.filter((r) => r.is_active).length} Aktif Koltuk
            </span>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            {rooms
              .filter((r) => r.is_active)
              .map((room) => {
                const activeApp = [...board.in_treatment, ...board.waiting, ...board.arrived].find(
                  (a) => a.treatment_room_id === room.id || a.treatment_room?.id === room.id
                );
                const isOccupied = !!activeApp;

                return (
                  <div
                    key={room.id}
                    onClick={() => activeApp && handleOpenModal(activeApp, 'room')}
                    className={`p-4 rounded-xl border transition-all ${
                      isOccupied
                        ? 'bg-purple-50/80 border-purple-300 hover:border-purple-500 cursor-pointer shadow-sm'
                        : 'bg-gray-50 border-gray-200 text-gray-400'
                    }`}
                  >
                    <div className="flex items-center justify-between mb-2">
                      <span className="font-bold text-gray-900 text-sm flex items-center gap-1.5">
                        <Armchair className={`w-4 h-4 ${isOccupied ? 'text-purple-600' : 'text-gray-400'}`} />
                        {room.name}
                      </span>
                      {isOccupied && activeApp ? (
                        <Badge variant={activeApp.status === 'IN_TREATMENT' ? 'info' : 'warning'}>
                          {activeApp.status === 'IN_TREATMENT' ? 'İşlemde' : 'Bekliyor'}
                        </Badge>
                      ) : (
                        <span className="text-xs font-semibold px-2 py-0.5 bg-gray-200 text-gray-600 rounded">
                          Boş
                        </span>
                      )}
                    </div>

                    {isOccupied && activeApp ? (
                      <div className="space-y-1 text-xs text-gray-700">
                        <div className="font-bold text-gray-900 text-sm truncate">
                          {activeApp.patient?.first_name} {activeApp.patient?.last_name}
                        </div>
                        <div className="text-gray-600 truncate">
                          Doktor: <span className="font-medium text-gray-800">{activeApp.doctor?.first_name} {activeApp.doctor?.last_name}</span>
                        </div>
                        <div className="text-gray-600 truncate">
                          Hizmet: <span className="font-medium text-gray-800">{activeApp.service?.name}</span>
                        </div>
                        {activeApp.treatment_started_at && (
                          <div className="text-purple-800 font-semibold mt-1">
                            Başlangıç: {new Date(activeApp.treatment_started_at).toLocaleTimeString('tr-TR', { hour: '2-digit', minute: '2-digit' })}
                          </div>
                        )}
                      </div>
                    ) : (
                      <div className="text-xs text-gray-400 py-2">
                        Şu anda bu koltukta hasta bulunmuyor.
                      </div>
                    )}
                  </div>
                );
              })}
          </div>
        </div>
      )}


      {/* Live Board Grid Sections */}
      {board && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Column 1: Resepsiyon & Bekleme Odası (ARRIVED & WAITING) */}
          <div className="space-y-4">
            <div className="bg-amber-500 text-white px-4 py-2.5 rounded-t-xl font-semibold text-sm flex items-center justify-between shadow-sm">
              <span className="flex items-center gap-2">
                <Clock className="w-4 h-4" /> Resepsiyon & Bekleme Odası
              </span>
              <span className="bg-amber-600 text-xs px-2 py-0.5 rounded-full font-bold">
                {board.arrived.length + board.waiting.length}
              </span>
            </div>

            <div className="space-y-3 max-h-[600px] overflow-y-auto pr-1">
              {[...filterList(board.arrived), ...filterList(board.waiting)].map((app) => (
                <div
                  key={app.id}
                  className="bg-white p-4 rounded-xl border border-amber-200 shadow-sm space-y-3 hover:border-amber-400 transition-colors"
                >
                  <div className="flex items-start justify-between">
                    <div>
                      <div className="font-bold text-gray-900 text-base">
                        {app.patient?.first_name} {app.patient?.last_name}
                      </div>
                      <div className="text-xs text-gray-500 mt-0.5">
                        Doktor: <span className="font-medium text-gray-700">{app.doctor?.first_name} {app.doctor?.last_name}</span>
                      </div>
                      <div className="text-xs text-gray-500">
                        Hizmet: <span className="font-medium text-gray-700">{app.service?.name}</span>
                      </div>
                    </div>
                    <Badge variant={app.status === 'ARRIVED' ? 'default' : 'warning'}>
                      {app.status === 'ARRIVED' ? 'Resepsiyonda' : 'Bekleme Odasında'}
                    </Badge>
                  </div>

                  {/* Medical Warning Alert */}
                  {app.has_medical_warning && (
                    <div className="p-2 bg-red-50 border border-red-200 rounded-lg text-xs text-red-700 font-medium flex items-center gap-1.5">
                      <AlertTriangle className="w-4 h-4 text-red-600 flex-shrink-0" />
                      <span>{app.medical_warning_summary}</span>
                    </div>
                  )}

                  {/* Room & Timing */}
                  <div className="flex flex-wrap items-center gap-2 text-xs text-gray-600 bg-gray-50 p-2 rounded-lg">
                    <span>
                      Oda/Koltuk:{' '}
                      <strong className="text-gray-900">
                        {app.treatment_room?.name || 'Atanmadı'}
                      </strong>
                    </span>
                    {app.waiting_duration_minutes !== undefined && (
                      <span className="text-amber-700 font-semibold ml-auto">
                        Bekleme: {app.waiting_duration_minutes} dk
                      </span>
                    )}
                  </div>

                  {/* Action Buttons */}
                  <div className="flex flex-wrap items-center gap-2 pt-1 border-t border-gray-100">
                    {app.status === 'ARRIVED' && (
                      <button
                        onClick={() => handleOpenModal(app, 'waiting')}
                        className="px-2.5 py-1.5 bg-amber-600 text-white rounded text-xs font-medium hover:bg-amber-700"
                      >
                        Bekleme Salonuna Al
                      </button>
                    )}
                    <button
                      onClick={() => handleOpenModal(app, 'room')}
                      className="px-2.5 py-1.5 bg-purple-100 text-purple-800 rounded text-xs font-medium hover:bg-purple-200"
                    >
                      Koltuk/Oda Ata
                    </button>
                    <button
                      onClick={() => handleOpenModal(app, 'no_show')}
                      className="px-2.5 py-1.5 bg-gray-100 text-gray-700 rounded text-xs font-medium hover:bg-gray-200 ml-auto"
                    >
                      Gelmedi
                    </button>
                  </div>
                </div>
              ))}

              {board.arrived.length === 0 && board.waiting.length === 0 && (
                <div className="p-8 text-center bg-white border border-gray-200 rounded-xl text-gray-400 text-sm">
                  Bekleyen hasta bulunmuyor.
                </div>
              )}
            </div>
          </div>

          {/* Column 2: Koltukta / İşlemde (IN_TREATMENT) */}
          <div className="space-y-4">
            <div className="bg-purple-600 text-white px-4 py-2.5 rounded-t-xl font-semibold text-sm flex items-center justify-between shadow-sm">
              <span className="flex items-center gap-2">
                <Armchair className="w-4 h-4" /> Koltukta / İşlemde
              </span>
              <span className="bg-purple-700 text-xs px-2 py-0.5 rounded-full font-bold">
                {board.in_treatment.length}
              </span>
            </div>

            <div className="space-y-3 max-h-[600px] overflow-y-auto pr-1">
              {filterList(board.in_treatment).map((app) => (
                <div
                  key={app.id}
                  className="bg-white p-4 rounded-xl border border-purple-200 shadow-sm space-y-3 hover:border-purple-400 transition-colors"
                >
                  <div className="flex items-start justify-between">
                    <div>
                      <div className="font-bold text-gray-900 text-base">
                        {app.patient?.first_name} {app.patient?.last_name}
                      </div>
                      <div className="text-xs text-gray-500 mt-0.5">
                        Doktor: <span className="font-medium text-gray-700">{app.doctor?.first_name} {app.doctor?.last_name}</span>
                      </div>
                      <div className="text-xs text-gray-500">
                        Hizmet: <span className="font-medium text-gray-700">{app.service?.name}</span>
                      </div>
                    </div>
                    <Badge variant="info">İşlemde</Badge>
                  </div>

                  {/* Medical Warning Alert */}
                  {app.has_medical_warning && (
                    <div className="p-2 bg-red-50 border border-red-200 rounded-lg text-xs text-red-700 font-medium flex items-center gap-1.5">
                      <AlertTriangle className="w-4 h-4 text-red-600 flex-shrink-0" />
                      <span>{app.medical_warning_summary}</span>
                    </div>
                  )}

                  <div className="bg-purple-50 p-2.5 rounded-lg text-xs text-purple-900 space-y-1">
                    <div>
                      Koltuk:{' '}
                      <strong className="font-bold">
                        {app.treatment_room?.name || 'Genel Koltuk'}
                      </strong>
                    </div>
                    {app.treatment_started_at && (
                      <div>
                        Başlangıç Saati: {new Date(app.treatment_started_at).toLocaleTimeString('tr-TR', { hour: '2-digit', minute: '2-digit' })}
                      </div>
                    )}
                  </div>
                </div>
              ))}

              {board.in_treatment.length === 0 && (
                <div className="p-8 text-center bg-white border border-gray-200 rounded-xl text-gray-400 text-sm">
                  Şu anda koltukta aktif işlemde hasta yok.
                </div>
              )}
            </div>
          </div>

          {/* Column 3: Gelecek Randevular (UPCOMING / CONFIRMED) */}
          <div className="space-y-4">
            <div className="bg-blue-600 text-white px-4 py-2.5 rounded-t-xl font-semibold text-sm flex items-center justify-between shadow-sm">
              <span className="flex items-center gap-2">
                <Calendar className="w-4 h-4" /> Gelecek Randevular
              </span>
              <span className="bg-blue-700 text-xs px-2 py-0.5 rounded-full font-bold">
                {board.upcoming.length}
              </span>
            </div>

            <div className="space-y-3 max-h-[600px] overflow-y-auto pr-1">
              {filterList(board.upcoming).map((app) => (
                <div
                  key={app.id}
                  className="bg-white p-4 rounded-xl border border-gray-200 shadow-sm space-y-3 hover:border-blue-300 transition-colors"
                >
                  <div className="flex items-start justify-between">
                    <div>
                      <div className="font-bold text-gray-900 text-base">
                        {app.patient?.first_name} {app.patient?.last_name}
                      </div>
                      <div className="text-xs text-gray-500 mt-0.5">
                        Saat:{' '}
                        <strong className="text-blue-700 font-semibold">
                          {new Date(app.start_datetime).toLocaleTimeString('tr-TR', { hour: '2-digit', minute: '2-digit' })}
                        </strong>
                      </div>
                      <div className="text-xs text-gray-500">
                        Doktor: <span className="font-medium text-gray-700">{app.doctor?.first_name} {app.doctor?.last_name}</span>
                      </div>
                    </div>
                    <Badge variant="default">Onaylı</Badge>
                  </div>

                  {app.is_late && (
                    <div className="p-1.5 bg-amber-50 border border-amber-200 rounded text-xs text-amber-800 font-medium">
                      Geç Geldi ({app.late_minutes} dk gecikme)
                    </div>
                  )}

                  {/* Check-In Button */}
                  <div className="flex items-center justify-between pt-2 border-t border-gray-100">
                    <button
                      onClick={() => handleOpenModal(app, 'check_in')}
                      className="px-3 py-1.5 bg-blue-600 text-white rounded text-xs font-semibold hover:bg-blue-700 flex items-center gap-1"
                    >
                      <UserCheck className="w-3.5 h-3.5" /> Check-In Yap
                    </button>
                    <button
                      onClick={() => handleOpenModal(app, 'cancel')}
                      className="text-xs text-red-600 hover:underline"
                    >
                      İptal
                    </button>
                  </div>
                </div>
              ))}

              {board.upcoming.length === 0 && (
                <div className="p-8 text-center bg-white border border-gray-200 rounded-xl text-gray-400 text-sm">
                  Gelecek randevu yok.
                </div>
              )}
            </div>
          </div>
        </div>
      )}

      {/* Action Modal */}
      {actionModalType && selectedApp && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
          <div className="bg-white rounded-xl max-w-md w-full p-6 space-y-4 shadow-xl">
            <h3 className="text-lg font-bold text-gray-900">
              {actionModalType === 'check_in' && 'Hasta Giriş Yap (Check-In)'}
              {actionModalType === 'waiting' && 'Bekleme Salonuna Al'}
              {actionModalType === 'room' && 'Tedavi Odası / Koltuk Ata'}
              {actionModalType === 'no_show' && 'Gelmedi İşaretle'}
              {actionModalType === 'cancel' && 'Randevu İptal Et'}
            </h3>

            <p className="text-sm text-gray-600">
              Hasta:{' '}
              <strong>
                {selectedApp.patient?.first_name} {selectedApp.patient?.last_name}
              </strong>
            </p>

            {actionError && (
              <div className="p-3 bg-red-50 text-red-700 text-xs rounded-lg border border-red-200">
                {actionError}
              </div>
            )}

            {actionModalType === 'room' && (
              <div>
                <label className="block text-xs font-semibold text-gray-700 mb-1">
                  Tedavi Odası / Koltuk Seçin
                </label>
                <select
                  className="w-full border border-gray-300 rounded-lg p-2 text-sm focus:ring-2 focus:ring-blue-500"
                  value={selectedRoomId}
                  onChange={(e) => setSelectedRoomId(e.target.value)}
                >
                  <option value="">-- Oda Seçilmedi --</option>
                  {rooms.map((r) => (
                    <option key={r.id} value={r.id}>
                      {r.name} ({r.code || 'Kod yok'})
                    </option>
                  ))}
                </select>
              </div>
            )}

            {actionModalType !== 'room' && (
              <div>
                <label className="block text-xs font-semibold text-gray-700 mb-1">
                  Not / Açıklama (Opsiyonel)
                </label>
                <textarea
                  className="w-full border border-gray-300 rounded-lg p-2 text-sm focus:ring-2 focus:ring-blue-500"
                  rows={3}
                  placeholder="Geliş notu, gecikme veya iptal nedeni..."
                  value={modalNote}
                  onChange={(e) => setModalNote(e.target.value)}
                />
              </div>
            )}

            <div className="flex justify-end gap-3 pt-2">
              <button
                type="button"
                onClick={handleCloseModal}
                className="px-4 py-2 border border-gray-300 rounded-lg text-sm text-gray-700 hover:bg-gray-50"
              >
                Vazgeç
              </button>
              <button
                type="button"
                onClick={handleExecuteAction}
                disabled={actionLoading}
                className="px-4 py-2 bg-blue-600 text-white rounded-lg text-sm font-semibold hover:bg-blue-700 disabled:opacity-50"
              >
                {actionLoading ? 'İşleniyor...' : 'Onayla'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

import React, { useState, useEffect } from 'react';
import { Armchair, Plus, Edit2, Power, AlertCircle } from 'lucide-react';
import { phase15Api } from '../../lib/api/phase15Api';
import { TreatmentRoom } from '../../types/phase15';
import { Badge } from '../../components/ui/Badge';

export const AdminTreatmentRoomsPage: React.FC = () => {
  const [rooms, setRooms] = useState<TreatmentRoom[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [includeInactive, setIncludeInactive] = useState(true);

  // Modal State
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [editingRoom, setEditingRoom] = useState<TreatmentRoom | null>(null);
  const [name, setName] = useState('');
  const [code, setCode] = useState('');
  const [roomType, setRoomType] = useState('POLICLINIC');
  const [notes, setNotes] = useState('');
  const [modalError, setModalError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const fetchRooms = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await phase15Api.getTreatmentRooms(includeInactive);
      setRooms(data);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Tedavi odaları yüklenemedi.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchRooms();
  }, [includeInactive]);

  const handleOpenCreateModal = () => {
    setEditingRoom(null);
    setName('');
    setCode('');
    setRoomType('POLICLINIC');
    setNotes('');
    setModalError(null);
    setIsModalOpen(true);
  };

  const handleOpenEditModal = (room: TreatmentRoom) => {
    setEditingRoom(room);
    setName(room.name);
    setCode(room.code || '');
    setRoomType(room.room_type || 'POLICLINIC');
    setNotes(room.notes || '');
    setModalError(null);
    setIsModalOpen(true);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!name.trim()) {
      setModalError('Oda adı zorunludur.');
      return;
    }

    setSubmitting(true);
    setModalError(null);

    try {
      if (editingRoom) {
        await phase15Api.updateTreatmentRoom(editingRoom.id, {
          name: name.trim(),
          code: code.trim() || undefined,
          room_type: roomType,
          notes: notes.trim() || undefined,
        });
      } else {
        await phase15Api.createTreatmentRoom({
          name: name.trim(),
          code: code.trim() || undefined,
          room_type: roomType,
          notes: notes.trim() || undefined,
        });
      }
      setIsModalOpen(false);
      await fetchRooms();
    } catch (err: any) {
      setModalError(err.response?.data?.detail || 'İşlem sırasında bir hata oluştu.');
    } finally {
      setSubmitting(false);
    }
  };

  const handleToggleActiveStatus = async (room: TreatmentRoom) => {
    try {
      await phase15Api.updateTreatmentRoom(room.id, {
        is_active: !room.is_active,
      });
      await fetchRooms();
    } catch (err: any) {
      alert(err.response?.data?.detail || 'Durum değiştirilemedi.');
    }
  };

  if (loading && rooms.length === 0) {
    return (
      <div className="flex items-center justify-center min-h-[400px]">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600"></div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Title & Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 flex items-center gap-2">
            <Armchair className="w-7 h-7 text-blue-600" />
            Tedavi Odaları ve Koltuklar
          </h1>
          <p className="text-gray-500 text-sm mt-1">
            Klinik içindeki poliklinik koltuklarını, ameliyathane ve röntgen odalarını yönetin.
          </p>
        </div>

        <div className="flex items-center gap-3">
          <label className="flex items-center gap-2 text-sm text-gray-600 bg-white px-3 py-2 border border-gray-300 rounded-lg cursor-pointer">
            <input
              type="checkbox"
              checked={includeInactive}
              onChange={(e) => setIncludeInactive(e.target.checked)}
              className="rounded text-blue-600 focus:ring-blue-500"
            />
            <span>Pasif Odaları Göster</span>
          </label>

          <button
            onClick={handleOpenCreateModal}
            className="flex items-center gap-1.5 px-4 py-2 bg-blue-600 text-white rounded-lg text-sm font-semibold hover:bg-blue-700 transition-colors shadow-sm"
          >
            <Plus className="w-4 h-4" /> Yeni Oda / Koltuk Ekle
          </button>
        </div>
      </div>

      {error && (
        <div className="p-4 bg-red-50 border border-red-200 rounded-lg text-red-700 text-sm flex items-center gap-2">
          <AlertCircle className="w-5 h-5 flex-shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* Grid List */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {rooms.map((room) => (
          <div
            key={room.id}
            className={`bg-white p-5 rounded-xl border ${
              room.is_active ? 'border-gray-200 shadow-sm' : 'border-gray-200 bg-gray-50 opacity-75'
            } space-y-4`}
          >
            <div className="flex items-start justify-between">
              <div>
                <h3 className="font-bold text-gray-900 text-lg flex items-center gap-2">
                  {room.name}
                  {room.code && (
                    <span className="text-xs bg-gray-100 text-gray-600 px-2 py-0.5 rounded font-mono">
                      {room.code}
                    </span>
                  )}
                </h3>
                <span className="text-xs text-gray-500 font-medium">
                  {room.room_type === 'SURGERY' && 'Cerrahi Ameliyathane'}
                  {room.room_type === 'IMAGING' && 'Röntgen / Görüntüleme'}
                  {(!room.room_type || room.room_type === 'POLICLINIC') && 'Poliklinik Koltuğu'}
                </span>
              </div>
              <Badge variant={room.is_active ? 'success' : 'default'}>
                {room.is_active ? 'Aktif' : 'Pasif'}
              </Badge>
            </div>

            {room.notes && (
              <p className="text-xs text-gray-600 bg-gray-50 p-2.5 rounded-lg">
                {room.notes}
              </p>
            )}

            <div className="flex items-center justify-between pt-3 border-t border-gray-100">
              <button
                onClick={() => handleOpenEditModal(room)}
                className="text-xs font-semibold text-blue-600 hover:underline flex items-center gap-1"
              >
                <Edit2 className="w-3.5 h-3.5" /> Düzenle
              </button>

              <button
                onClick={() => handleToggleActiveStatus(room)}
                className={`text-xs font-semibold flex items-center gap-1 ${
                  room.is_active ? 'text-amber-600 hover:underline' : 'text-green-600 hover:underline'
                }`}
              >
                <Power className="w-3.5 h-3.5" />
                {room.is_active ? 'Pasife Al' : 'Yeniden Aktifleştir'}
              </button>
            </div>
          </div>
        ))}
      </div>

      {/* Create / Edit Modal */}
      {isModalOpen && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
          <form onSubmit={handleSubmit} className="bg-white rounded-xl max-w-md w-full p-6 space-y-4 shadow-xl">
            <h3 className="text-lg font-bold text-gray-900">
              {editingRoom ? 'Tedavi Odası Düzenle' : 'Yeni Tedavi Odası / Koltuk Ekle'}
            </h3>

            {modalError && (
              <div className="p-3 bg-red-50 border border-red-200 text-red-700 text-xs rounded-lg">
                {modalError}
              </div>
            )}

            <div>
              <label className="block text-xs font-semibold text-gray-700 mb-1">
                Oda / Koltuk Adı *
              </label>
              <input
                type="text"
                required
                placeholder="Örn: Koltuk 1, Cerrahi Oda A"
                className="w-full border border-gray-300 rounded-lg p-2 text-sm focus:ring-2 focus:ring-blue-500"
                value={name}
                onChange={(e) => setName(e.target.value)}
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-gray-700 mb-1">
                Oda Kodu / Tanımlayıcı
              </label>
              <input
                type="text"
                placeholder="Örn: K-01, SURG-01"
                className="w-full border border-gray-300 rounded-lg p-2 text-sm focus:ring-2 focus:ring-blue-500"
                value={code}
                onChange={(e) => setCode(e.target.value)}
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-gray-700 mb-1">
                Oda / Birim Tipi
              </label>
              <select
                className="w-full border border-gray-300 rounded-lg p-2 text-sm focus:ring-2 focus:ring-blue-500"
                value={roomType}
                onChange={(e) => setRoomType(e.target.value)}
              >
                <option value="POLICLINIC">Poliklinik Koltuğu</option>
                <option value="SURGERY">Cerrahi Ameliyathane</option>
                <option value="IMAGING">Röntgen / Görüntüleme Odası</option>
              </select>
            </div>

            <div>
              <label className="block text-xs font-semibold text-gray-700 mb-1">
                Notlar / Ekipman Detayı
              </label>
              <textarea
                rows={3}
                placeholder="Örn: Endodonti mikroskobu mevcut, sol el kullanımı uyumlu."
                className="w-full border border-gray-300 rounded-lg p-2 text-sm focus:ring-2 focus:ring-blue-500"
                value={notes}
                onChange={(e) => setNotes(e.target.value)}
              />
            </div>

            <div className="flex justify-end gap-3 pt-2">
              <button
                type="button"
                onClick={() => setIsModalOpen(false)}
                className="px-4 py-2 border border-gray-300 rounded-lg text-sm text-gray-700 hover:bg-gray-50"
              >
                Vazgeç
              </button>
              <button
                type="submit"
                disabled={submitting}
                className="px-4 py-2 bg-blue-600 text-white rounded-lg text-sm font-semibold hover:bg-blue-700 disabled:opacity-50"
              >
                {submitting ? 'Kaydediliyor...' : 'Kaydet'}
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
};

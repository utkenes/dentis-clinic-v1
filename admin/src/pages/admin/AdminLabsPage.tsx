import React, { useState, useEffect } from 'react';
import { Building2, Plus, AlertCircle, Edit } from 'lucide-react';
import { labsApi } from '../../lib/api/labsApi';
import { DentalLabResponse } from '../../types';
import { Badge } from '../../components/ui/Badge';

export const AdminLabsPage: React.FC = () => {
  const [labs, setLabs] = useState<DentalLabResponse[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [isModalOpen, setIsModalOpen] = useState(false);
  const [editingLab, setEditingLab] = useState<DentalLabResponse | null>(null);
  const [name, setName] = useState('');
  const [contactName, setContactName] = useState('');
  const [phone, setPhone] = useState('');
  const [email, setEmail] = useState('');
  const [address, setAddress] = useState('');
  const [notes, setNotes] = useState('');
  const [saving, setSaving] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);

  const fetchLabs = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await labsApi.getDentalLabs(false); // fetch all including inactive
      setLabs(data);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Laboratuvar listesi yüklenemedi.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchLabs();
  }, []);

  const handleOpenNew = () => {
    setEditingLab(null);
    setName('');
    setContactName('');
    setPhone('');
    setEmail('');
    setAddress('');
    setNotes('');
    setFormError(null);
    setIsModalOpen(true);
  };

  const handleOpenEdit = (l: DentalLabResponse) => {
    setEditingLab(l);
    setName(l.name);
    setContactName(l.contact_name || '');
    setPhone(l.phone || '');
    setEmail(l.email || '');
    setAddress(l.address || '');
    setNotes(l.notes || '');
    setFormError(null);
    setIsModalOpen(true);
  };

  const handleToggleActive = async (labId: number, currentActive: boolean) => {
    try {
      await labsApi.updateDentalLab(labId, { is_active: !currentActive });
      fetchLabs();
    } catch (err: any) {
      alert(err.response?.data?.detail || 'Laboratuvar durumu değiştirilemedi.');
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!name.trim()) return;
    setSaving(true);
    setFormError(null);

    try {
      if (editingLab) {
        await labsApi.updateDentalLab(editingLab.id, {
          name: name.trim(),
          contact_name: contactName || undefined,
          phone: phone || undefined,
          email: email || undefined,
          address: address || undefined,
          notes: notes || undefined,
        });
      } else {
        await labsApi.createDentalLab({
          name: name.trim(),
          contact_name: contactName || undefined,
          phone: phone || undefined,
          email: email || undefined,
          address: address || undefined,
          notes: notes || undefined,
        });
      }
      setIsModalOpen(false);
      fetchLabs();
    } catch (err: any) {
      setFormError(err.response?.data?.detail || 'Laboratuvar kaydedilemedi.');
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="p-6 max-w-7xl mx-auto space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 flex items-center gap-2">
            <Building2 className="w-6 h-6 text-blue-600" />
            Dental Laboratuvar Dizini
          </h1>
          <p className="text-sm text-gray-500">Klinik anlaşmalı dental laboratuvar iletişim ve yetki yönetimi.</p>
        </div>
        <button
          onClick={handleOpenNew}
          className="inline-flex items-center justify-center gap-2 px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white font-medium rounded-lg text-sm transition-colors shadow-sm"
        >
          <Plus className="w-4 h-4" />
          Yeni Lab Ekle
        </button>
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
          <button onClick={fetchLabs} className="px-3 py-1 bg-red-100 hover:bg-red-200 rounded text-sm font-medium">
            Tekrar Dene
          </button>
        </div>
      ) : labs.length === 0 ? (
        <div className="text-center py-12 bg-gray-50 rounded-xl border border-dashed border-gray-300">
          <Building2 className="w-12 h-12 text-gray-400 mx-auto mb-3" />
          <h4 className="text-base font-medium text-gray-900">Laboratuvar kaydı bulunamadı</h4>
          <p className="text-sm text-gray-500 mt-1">Sisteme henüz laboratuvar eklenmemiş.</p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {labs.map((lab) => (
            <div key={lab.id} className="bg-white border border-gray-200 rounded-xl p-5 shadow-sm space-y-3 flex flex-col justify-between">
              <div className="space-y-2">
                <div className="flex items-center justify-between">
                  <h3 className="font-bold text-base text-gray-900">{lab.name}</h3>
                  <Badge variant={lab.is_active ? 'success' : 'default'}>
                    {lab.is_active ? 'Aktif' : 'Pasif'}
                  </Badge>
                </div>
                {lab.contact_name && <p className="text-xs text-gray-600">İletişim: <strong>{lab.contact_name}</strong></p>}
                {lab.phone && <p className="text-xs text-gray-600">Tel: {lab.phone}</p>}
                {lab.email && <p className="text-xs text-gray-600">E-posta: {lab.email}</p>}
                {lab.address && <p className="text-xs text-gray-500 italic">{lab.address}</p>}
              </div>

              <div className="pt-3 border-t border-gray-100 flex items-center justify-between">
                <button
                  onClick={() => handleOpenEdit(lab)}
                  className="text-xs text-blue-600 hover:text-blue-700 font-medium flex items-center gap-1"
                >
                  <Edit className="w-3.5 h-3.5" /> Düzenle
                </button>
                <button
                  onClick={() => handleToggleActive(lab.id, lab.is_active)}
                  className={`text-xs font-medium px-2.5 py-1 rounded-md transition-colors ${
                    lab.is_active ? 'bg-red-50 text-red-600 hover:bg-red-100' : 'bg-emerald-50 text-emerald-600 hover:bg-emerald-100'
                  }`}
                >
                  {lab.is_active ? 'Pasife Al (Soft Deactivate)' : 'Aktifleştir'}
                </button>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Lab Form Modal */}
      {isModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">
          <div className="bg-white rounded-2xl max-w-md w-full p-6 space-y-4">
            <h3 className="text-lg font-bold text-gray-900">
              {editingLab ? 'Laboratuvar Bilgilerini Düzenle' : 'Yeni Laboratuvar Ekle'}
            </h3>

            {formError && (
              <div className="p-3 bg-red-50 text-red-700 text-sm rounded-lg flex items-center gap-2">
                <AlertCircle className="w-4 h-4 text-red-500" />
                <span>{formError}</span>
              </div>
            )}

            <form onSubmit={handleSubmit} className="space-y-3">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Laboratuvar Adı *</label>
                <input
                  type="text"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  required
                  placeholder="ör. DentArt Protez Lab"
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm"
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">İletişim Kişisi</label>
                <input
                  type="text"
                  value={contactName}
                  onChange={(e) => setContactName(e.target.value)}
                  placeholder="ör. Ahmet Bey"
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm"
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Telefon</label>
                  <input
                    type="text"
                    value={phone}
                    onChange={(e) => setPhone(e.target.value)}
                    placeholder="0212 555 0000"
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">E-posta</label>
                  <input
                    type="email"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="info@lab.com"
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm"
                  />
                </div>
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Adres</label>
                <input
                  type="text"
                  value={address}
                  onChange={(e) => setAddress(e.target.value)}
                  placeholder="Karaköy / İstanbul"
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm"
                />
              </div>

              <div className="flex justify-end gap-3 pt-3 border-t border-gray-200">
                <button
                  type="button"
                  onClick={() => setIsModalOpen(false)}
                  className="px-4 py-2 border border-gray-300 text-gray-700 rounded-lg text-sm hover:bg-gray-50"
                >
                  İptal
                </button>
                <button
                  type="submit"
                  disabled={saving}
                  className="px-4 py-2 bg-blue-600 text-white rounded-lg text-sm font-medium hover:bg-blue-700 disabled:opacity-50"
                >
                  {saving ? 'Kaydediliyor...' : 'Kaydet'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};

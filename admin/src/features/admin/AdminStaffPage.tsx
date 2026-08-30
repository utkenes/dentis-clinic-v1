import React, { useState, useEffect } from 'react';
import { UserCheck, Plus, KeyRound, CheckCircle2, XCircle } from 'lucide-react';
import { adminStaffApi } from '../../lib/api/adminStaffApi';
import { StaffListItem } from '../../types';
import { StaffFormModal } from './StaffFormModal';

export const AdminStaffPage: React.FC = () => {
  const [staffList, setStaffList] = useState<StaffListItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [isModalOpen, setIsModalOpen] = useState(false);
  const [selectedStaffForPassword, setSelectedStaffForPassword] = useState<StaffListItem | null>(null);
  const [newPassword, setNewPassword] = useState('');
  const [resetSuccessMsg, setResetSuccessMsg] = useState<string | null>(null);
  const [resetLoading, setResetLoading] = useState(false);

  const fetchStaff = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await adminStaffApi.getStaffList();
      setStaffList(data);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Personeller yüklenirken bir hata oluştu.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchStaff();
  }, []);

  const handleToggleStatus = async (staff: StaffListItem) => {
    try {
      const updated = await adminStaffApi.updateStaffStatus(staff.id, !staff.is_active);
      setStaffList((prev) => prev.map((s) => (s.id === updated.id ? updated : s)));
    } catch (err: any) {
      alert(err.response?.data?.detail || 'Personel durumu güncellenemedi.');
    }
  };

  const handleResetPasswordSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedStaffForPassword || !newPassword.trim()) return;

    setResetLoading(true);
    setResetSuccessMsg(null);
    try {
      await adminStaffApi.resetStaffPassword(selectedStaffForPassword.id, newPassword.trim());
      setResetSuccessMsg(`Şifre başarıyla güncellendi ve denetim günlüğüne kaydedildi!`);
      setNewPassword('');
    } catch (err: any) {
      alert(err.response?.data?.detail || 'Şifre sıfırlanamadı.');
    } finally {
      setResetLoading(false);
    }
  };

  return (
    <div className="p-6 max-w-7xl mx-auto space-y-6">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 flex items-center gap-2">
            <UserCheck className="w-7 h-7 text-sky-600" />
            <span>Personel Yönetimi (STAFF)</span>
          </h1>
          <p className="text-sm text-gray-500 mt-1">
            Klinik resepsiyon ve destek personeli hesaplarını yönetin. Public kayıt kapalıdır.
          </p>
        </div>

        <button
          onClick={() => setIsModalOpen(true)}
          className="flex items-center gap-2 px-4 py-2.5 bg-sky-600 hover:bg-sky-700 text-white rounded-xl text-xs font-semibold shadow-sm transition-colors"
        >
          <Plus className="w-4 h-4" />
          <span>Yeni Personel Tanımla</span>
        </button>
      </div>

      {error && (
        <div className="p-4 bg-red-50 border border-red-200 rounded-xl text-red-700 text-sm">
          {error}
        </div>
      )}

      {/* Staff List Table */}
      <div className="bg-white border border-gray-200 rounded-xl shadow-sm overflow-hidden">
        {loading ? (
          <div className="p-12 text-center text-gray-500 text-sm">Personel hesapları yükleniyor...</div>
        ) : staffList.length === 0 ? (
          <div className="p-12 text-center text-gray-500 text-sm">
            Kayıtlı personel bulunamadı. "Yeni Personel Tanımla" butonuyla yeni hesap oluşturabilirsiniz.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm text-gray-600">
              <thead className="bg-gray-50 text-gray-700 font-semibold border-b border-gray-200">
                <tr>
                  <th className="px-6 py-3.5">E-Posta Adresi</th>
                  <th className="px-6 py-3.5">Rol</th>
                  <th className="px-6 py-3.5">Durum</th>
                  <th className="px-6 py-3.5">Oluşturulma Tarihi</th>
                  <th className="px-6 py-3.5 text-right">Aksiyonlar</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {staffList.map((staff) => (
                  <tr key={staff.id} className="hover:bg-gray-50/80 transition-colors">
                    <td className="px-6 py-4 font-semibold text-gray-900">{staff.email}</td>

                    <td className="px-6 py-4">
                      <span className="px-2.5 py-1 rounded-full text-xs font-semibold bg-sky-50 text-sky-700 border border-sky-200">
                        {staff.role}
                      </span>
                    </td>

                    <td className="px-6 py-4">
                      {staff.is_active ? (
                        <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs font-semibold bg-emerald-50 text-emerald-700 border border-emerald-200">
                          <CheckCircle2 className="w-3.5 h-3.5" />
                          <span>Aktif</span>
                        </span>
                      ) : (
                        <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs font-semibold bg-gray-100 text-gray-600 border border-gray-300">
                          <XCircle className="w-3.5 h-3.5" />
                          <span>Pasif</span>
                        </span>
                      )}
                    </td>

                    <td className="px-6 py-4 text-xs text-gray-500">
                      {new Date(staff.created_at).toLocaleDateString('tr-TR', {
                        day: '2-digit',
                        month: 'short',
                        year: 'numeric',
                      })}
                    </td>

                    <td className="px-6 py-4 text-right flex items-center justify-end gap-2">
                      <button
                        onClick={() => handleToggleStatus(staff)}
                        className={`px-3 py-1.5 rounded-lg text-xs font-semibold border transition-colors ${
                          staff.is_active
                            ? 'bg-gray-50 text-gray-700 border-gray-300 hover:bg-gray-100'
                            : 'bg-emerald-50 text-emerald-700 border-emerald-200 hover:bg-emerald-100'
                        }`}
                      >
                        {staff.is_active ? 'Deaktife Et' : 'Aktifleştir'}
                      </button>

                      <button
                        onClick={() => {
                          setSelectedStaffForPassword(staff);
                          setResetSuccessMsg(null);
                          setNewPassword('');
                        }}
                        className="flex items-center gap-1 px-3 py-1.5 bg-amber-50 hover:bg-amber-100 text-amber-800 border border-amber-200 rounded-lg text-xs font-semibold transition-colors"
                      >
                        <KeyRound className="w-3.5 h-3.5" />
                        <span>Şifre Sıfırla</span>
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Password Reset Modal */}
      {selectedStaffForPassword && (
        <div className="fixed inset-0 z-50 bg-black/50 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl max-w-md w-full p-6 shadow-xl relative space-y-4">
            <h3 className="font-bold text-lg text-gray-900 flex items-center gap-2">
              <KeyRound className="w-5 h-5 text-amber-600" />
              <span>Personel Şifresi Sıfırla</span>
            </h3>
            <p className="text-xs text-gray-500">
              <strong className="text-gray-900">{selectedStaffForPassword.email}</strong> hesabı için yeni şifre tanımlayın.
            </p>

            {resetSuccessMsg && (
              <div className="p-3 bg-emerald-50 text-emerald-800 border border-emerald-200 rounded-lg text-xs font-medium">
                {resetSuccessMsg}
              </div>
            )}

            <form onSubmit={handleResetPasswordSubmit} className="space-y-4">
              <div>
                <label className="block text-xs font-semibold text-gray-700 mb-1">Yeni Şifre *</label>
                <input
                  type="password"
                  value={newPassword}
                  onChange={(e) => setNewPassword(e.target.value)}
                  placeholder="••••••••"
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm focus:ring-2 focus:ring-amber-500 focus:outline-none"
                  required
                />
              </div>

              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setSelectedStaffForPassword(null)}
                  className="px-4 py-2 bg-gray-100 hover:bg-gray-200 text-gray-700 text-xs font-semibold rounded-lg"
                >
                  Kapat
                </button>
                <button
                  type="submit"
                  disabled={resetLoading}
                  className="px-4 py-2 bg-amber-600 hover:bg-amber-700 text-white text-xs font-semibold rounded-lg shadow-sm disabled:opacity-50"
                >
                  {resetLoading ? 'Güncelleniyor...' : 'Şifreyi Kaydet'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Staff Creation Modal */}
      {isModalOpen && (
        <StaffFormModal
          isOpen={isModalOpen}
          onClose={() => setIsModalOpen(false)}
          onSuccess={(newStaff) => {
            setIsModalOpen(false);
            setStaffList((prev) => [newStaff, ...prev]);
          }}
        />
      )}
    </div>
  );
};

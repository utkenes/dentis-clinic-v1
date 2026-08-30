import React, { useEffect, useState } from 'react';
import { User, Mail, Phone, Edit2, Save, X, CheckCircle2, AlertCircle } from 'lucide-react';
import { Card } from '../../components/ui/Card';
import { Button } from '../../components/ui/Button';
import { Input } from '../../components/ui/Input';
import { Spinner } from '../../components/ui/Spinner';
import { DoctorProfile } from '../../types';
import { getDoctorProfile, updateDoctorProfile } from '../../lib/api/doctorPortalApi';

export const DoctorProfilePage: React.FC = () => {
  const [profile, setProfile] = useState<DoctorProfile | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  // Edit Mode state
  const [isEditMode, setIsEditMode] = useState<boolean>(false);
  const [bio, setBio] = useState<string>('');
  const [phone, setPhone] = useState<string>('');
  const [imageUrl, setImageUrl] = useState<string>('');
  const [isSaving, setIsSaving] = useState<boolean>(false);
  const [successMessage, setSuccessMessage] = useState<string | null>(null);

  const fetchProfile = async () => {
    setIsLoading(true);
    setError(null);
    try {
      const data = await getDoctorProfile();
      setProfile(data);
      setBio(data.bio || '');
      setPhone(data.phone || '');
      setImageUrl(data.image_url || '');
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Profil verileri yüklenemedi.');
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchProfile();
  }, []);

  if (isLoading) {
    return (
      <div className="flex justify-center py-12">
        <Spinner size="lg" />
      </div>
    );
  }

  if (error || !profile) {
    return <div className="p-6 bg-red-50 text-red-700 rounded-xl">{error || 'Profil bulunamadı.'}</div>;
  }

  // Dirty State Detection
  const origBio = profile.bio || '';
  const origPhone = profile.phone || '';
  const origImageUrl = profile.image_url || '';

  const isDirty =
    bio.trim() !== origBio.trim() ||
    phone.trim() !== origPhone.trim() ||
    imageUrl.trim() !== origImageUrl.trim();

  const handleEnterEdit = () => {
    setBio(profile.bio || '');
    setPhone(profile.phone || '');
    setImageUrl(profile.image_url || '');
    setIsEditMode(true);
    setSuccessMessage(null);
    setError(null);
  };

  const handleCancelEdit = () => {
    setBio(profile.bio || '');
    setPhone(profile.phone || '');
    setImageUrl(profile.image_url || '');
    setIsEditMode(false);
    setError(null);
  };

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!isDirty) return;

    setIsSaving(true);
    setError(null);
    setSuccessMessage(null);

    // Build payload with ONLY changed fields
    const patchData: { bio?: string; phone?: string; image_url?: string } = {};
    if (bio.trim() !== origBio.trim()) patchData.bio = bio.trim();
    if (phone.trim() !== origPhone.trim()) patchData.phone = phone.trim();
    if (imageUrl.trim() !== origImageUrl.trim()) patchData.image_url = imageUrl.trim();

    try {
      const updated = await updateDoctorProfile(patchData);
      setProfile(updated);
      setBio(updated.bio || '');
      setPhone(updated.phone || '');
      setImageUrl(updated.image_url || '');
      setIsEditMode(false);
      setSuccessMessage('Profil bilgileriniz başarıyla güncellendi.');
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Profil güncellenirken hata oluştu.');
    } finally {
      setIsSaving(false);
    }
  };

  return (
    <div className="max-w-3xl space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Doktor Profilim</h1>
          <p className="text-sm text-gray-500">
            Kişisel bilgilerinizi ve iletişim detaylarınızı görüntüleyin ve düzenleyin.
          </p>
        </div>

        {!isEditMode && (
          <Button
            onClick={handleEnterEdit}
            className="bg-emerald-600 hover:bg-emerald-700 text-white font-semibold text-sm shadow-xs"
          >
            <Edit2 className="w-4 h-4 mr-2" />
            Düzenle
          </Button>
        )}
      </div>

      {successMessage && (
        <div className="p-4 bg-emerald-50 border border-emerald-200 text-emerald-800 rounded-xl flex items-center gap-2 text-sm">
          <CheckCircle2 className="w-5 h-5 text-emerald-600 flex-shrink-0" />
          <span>{successMessage}</span>
        </div>
      )}

      {error && isEditMode && (
        <div className="p-4 bg-red-50 border border-red-200 text-red-800 rounded-xl flex items-center gap-2 text-sm">
          <AlertCircle className="w-5 h-5 text-red-600 flex-shrink-0" />
          <span>{error}</span>
        </div>
      )}

      <Card className="p-6 space-y-6">
        {/* Header Summary */}
        <div className="flex items-center gap-4 pb-6 border-b">
          <div className="w-16 h-16 rounded-full bg-emerald-100 text-emerald-800 flex items-center justify-center text-xl font-bold border border-emerald-200 overflow-hidden">
            {profile.image_url ? (
              <img
                src={profile.image_url}
                alt="Profile"
                className="w-full h-full object-cover"
                onError={(e) => {
                  (e.target as HTMLElement).style.display = 'none';
                }}
              />
            ) : (
              <User className="w-8 h-8" />
            )}
          </div>
          <div>
            <h2 className="text-xl font-bold text-gray-900">
              Dr. {profile.first_name} {profile.last_name}
            </h2>
            <p className="text-sm font-medium text-emerald-700">{profile.specialty}</p>
            <div className="flex items-center gap-3 text-xs text-gray-500 mt-1">
              <span className="flex items-center gap-1">
                <Mail className="w-3.5 h-3.5 text-gray-400" /> {profile.email}
              </span>
              {profile.phone && (
                <span className="flex items-center gap-1">
                  <Phone className="w-3.5 h-3.5 text-gray-400" /> {profile.phone}
                </span>
              )}
            </div>
          </div>
        </div>

        {/* Read-Only View vs Edit Form */}
        {!isEditMode ? (
          <div className="space-y-4">
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="block text-xs font-semibold text-gray-500 mb-1">Ad Soyad</label>
                <p className="text-sm font-medium text-gray-900 bg-gray-50 p-2.5 rounded-lg border border-gray-200">
                  Dr. {profile.first_name} {profile.last_name}
                </p>
              </div>
              <div>
                <label className="block text-xs font-semibold text-gray-500 mb-1">E-Posta</label>
                <p className="text-sm font-medium text-gray-900 bg-gray-50 p-2.5 rounded-lg border border-gray-200">
                  {profile.email}
                </p>
              </div>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="block text-xs font-semibold text-gray-500 mb-1">Uzmanlık Alanı</label>
                <p className="text-sm font-medium text-gray-900 bg-gray-50 p-2.5 rounded-lg border border-gray-200">
                  {profile.specialty}
                </p>
              </div>
              <div>
                <label className="block text-xs font-semibold text-gray-500 mb-1">Telefon</label>
                <p className="text-sm font-medium text-gray-900 bg-gray-50 p-2.5 rounded-lg border border-gray-200">
                  {profile.phone || 'Belirtilmedi'}
                </p>
              </div>
            </div>

            <div>
              <label className="block text-xs font-semibold text-gray-500 mb-1">Biyografi / Özgeçmiş</label>
              <div className="text-sm text-gray-700 bg-gray-50 p-3 rounded-lg border border-gray-200 min-h-[80px] whitespace-pre-wrap">
                {profile.bio || 'Henüz biyografi eklenmedi.'}
              </div>
            </div>
          </div>
        ) : (
          <form onSubmit={handleSave} className="space-y-4">
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="block text-xs font-semibold text-gray-500 mb-1">Adınız (Değiştirilemez)</label>
                <Input type="text" value={profile.first_name} disabled className="bg-gray-100 text-gray-500" />
              </div>
              <div>
                <label className="block text-xs font-semibold text-gray-500 mb-1">Soyadınız (Değiştirilemez)</label>
                <Input type="text" value={profile.last_name} disabled className="bg-gray-100 text-gray-500" />
              </div>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="block text-xs font-semibold text-gray-500 mb-1">E-Posta (Değiştirilemez)</label>
                <Input type="text" value={profile.email} disabled className="bg-gray-100 text-gray-500" />
              </div>
              <div>
                <label className="block text-xs font-semibold text-gray-700 mb-1">Telefon</label>
                <Input
                  type="text"
                  placeholder="0532 000 00 00"
                  value={phone}
                  onChange={(e) => setPhone(e.target.value)}
                />
              </div>
            </div>

            <div>
              <label className="block text-xs font-semibold text-gray-700 mb-1">Profil Resim URL (Opsiyonel)</label>
              <Input
                type="text"
                placeholder="https://..."
                value={imageUrl}
                onChange={(e) => setImageUrl(e.target.value)}
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-gray-700 mb-1">Biyografi / Özgeçmiş</label>
              <textarea
                className="w-full rounded-lg border border-gray-300 p-3 text-sm min-h-[120px] focus:ring-2 focus:ring-emerald-500 focus:outline-none"
                placeholder="Klinik tecrübelerinizi ve özgeçmişinizi yazın..."
                value={bio}
                onChange={(e) => setBio(e.target.value)}
              />
            </div>

            <div className="pt-4 border-t flex justify-end gap-3">
              <Button
                type="button"
                onClick={handleCancelEdit}
                disabled={isSaving}
                className="bg-gray-100 hover:bg-gray-200 text-gray-700"
              >
                <X className="w-4 h-4 mr-1.5" />
                İptal
              </Button>
              <Button
                type="submit"
                disabled={!isDirty || isSaving}
                className={
                  !isDirty || isSaving
                    ? 'bg-gray-300 text-gray-500 cursor-not-allowed'
                    : 'bg-emerald-600 hover:bg-emerald-700 text-white'
                }
              >
                <Save className="w-4 h-4 mr-1.5" />
                {isSaving ? 'Kaydediliyor...' : 'Kaydet'}
              </Button>
            </div>
          </form>
        )}
      </Card>
    </div>
  );
};

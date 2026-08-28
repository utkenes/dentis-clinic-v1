import React, { useEffect, useState } from 'react';
import { User, Mail, Save, CheckCircle2 } from 'lucide-react';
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

  const [bio, setBio] = useState<string>('');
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

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setIsSaving(true);
    setError(null);
    setSuccessMessage(null);

    try {
      const updated = await updateDoctorProfile({
        bio: bio.trim() || undefined,
        image_url: imageUrl.trim() || undefined,
      });
      setProfile(updated);
      setSuccessMessage('Profil bilgileriniz başarıyla güncellendi.');
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Profil güncellenirken hata oluştu.');
    } finally {
      setIsSaving(false);
    }
  };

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

  return (
    <div className="max-w-3xl space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Doktor Profilim</h1>
        <p className="text-sm text-gray-500">
          Kişisel biyografinizi ve profil fotoğrafınızı yönetin.
        </p>
      </div>

      {successMessage && (
        <div className="p-4 bg-emerald-50 border border-emerald-200 text-emerald-800 rounded-xl flex items-center gap-2 text-sm">
          <CheckCircle2 className="w-5 h-5 text-emerald-600 flex-shrink-0" />
          <span>{successMessage}</span>
        </div>
      )}

      <Card className="p-6 space-y-6">
        {/* Header summary */}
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
            <p className="text-xs text-gray-500 flex items-center gap-1 mt-1">
              <Mail className="w-3.5 h-3.5 inline" /> {profile.email}
            </p>
          </div>
        </div>

        <form onSubmit={handleSave} className="space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold text-gray-600 mb-1">Adınız</label>
              <Input type="text" value={profile.first_name} disabled className="bg-gray-100" />
            </div>

            <div>
              <label className="block text-xs font-semibold text-gray-600 mb-1">Soyadınız</label>
              <Input type="text" value={profile.last_name} disabled className="bg-gray-100" />
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-gray-600 mb-1">Uzmanlık Alanı</label>
            <Input type="text" value={profile.specialty} disabled className="bg-gray-100" />
          </div>

          <div>
            <label className="block text-xs font-semibold text-gray-700 mb-1">
              Profil Resim URL (Opsiyonel)
            </label>
            <Input
              type="text"
              placeholder="https://..."
              value={imageUrl}
              onChange={(e) => setImageUrl(e.target.value)}
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-gray-700 mb-1">
              Biyografi / Özgeçmiş
            </label>
            <textarea
              className="w-full rounded-lg border border-gray-300 p-3 text-sm min-h-[120px]"
              placeholder="Klinik tecrübelerinizi, uzmanlık alanlarınızı ve hastalarınıza iletmek istediğiniz notları yazın..."
              value={bio}
              onChange={(e) => setBio(e.target.value)}
            />
          </div>

          <div className="pt-4 border-t flex justify-end">
            <Button
              type="submit"
              disabled={isSaving}
              className="bg-emerald-600 hover:bg-emerald-700 text-white"
            >
              <Save className="w-4 h-4 mr-2" />
              {isSaving ? 'Kaydediliyor...' : 'Değişiklikleri Kaydet'}
            </Button>
          </div>
        </form>
      </Card>
    </div>
  );
};

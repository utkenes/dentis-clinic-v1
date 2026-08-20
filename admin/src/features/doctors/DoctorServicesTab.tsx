import React, { useState, useEffect } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { doctorsApi } from '../../lib/api/doctorsApi';
import { servicesApi } from '../../lib/api/servicesApi';
import { useAuth } from '../../lib/auth/AuthContext';
import { Button } from '../../components/ui/Button';
import { Spinner } from '../../components/ui/Spinner';
import { AlertCircle, CheckCircle2 } from 'lucide-react';

export interface DoctorServicesTabProps {
  doctorId: number;
}

export const DoctorServicesTab: React.FC<DoctorServicesTabProps> = ({ doctorId }) => {
  const { role } = useAuth();
  const isAdmin = role === 'ADMIN';
  const queryClient = useQueryClient();

  const [selectedServiceIds, setSelectedServiceIds] = useState<number[]>([]);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const { data: allServices = [], isLoading: isLoadingServices } = useQuery({
    queryKey: ['services'],
    queryFn: () => servicesApi.getServices(),
  });

  const { data: assignedServices = [], isLoading: isLoadingDoctorServices } = useQuery({
    queryKey: ['doctor-services', doctorId],
    queryFn: () => doctorsApi.getDoctorServices(doctorId),
  });

  useEffect(() => {
    if (assignedServices) {
      setSelectedServiceIds(assignedServices.map((s) => s.id));
    }
  }, [assignedServices]);

  const updateMutation = useMutation({
    mutationFn: (ids: number[]) => doctorsApi.updateDoctorServices(doctorId, ids),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['doctor-services', doctorId] });
      queryClient.invalidateQueries({ queryKey: ['doctors'] });
      setSuccessMsg('Doktor hizmet eşleştirmeleri başarıyla güncellendi.');
      setErrorMsg(null);
    },
    onError: (err: any) => {
      setErrorMsg(err.response?.data?.detail || 'Hizmetler güncellenirken hata oluştu.');
      setSuccessMsg(null);
    },
  });

  const handleToggle = (serviceId: number) => {
    if (!isAdmin) return;
    setSelectedServiceIds((prev) =>
      prev.includes(serviceId) ? prev.filter((id) => id !== serviceId) : [...prev, serviceId]
    );
  };

  const handleSave = () => {
    if (!isAdmin) return;
    setSuccessMsg(null);
    setErrorMsg(null);
    updateMutation.mutate(selectedServiceIds);
  };

  if (isLoadingServices || isLoadingDoctorServices) {
    return (
      <div className="flex justify-center py-8">
        <Spinner />
      </div>
    );
  }

  return (
    <div className="space-y-4 py-2">
      <div className="flex items-center justify-between">
        <p className="text-xs text-gray-500 font-medium">
          Bu doktorun sunabildiği klinik hizmetlerini seçiniz.
        </p>
        {!isAdmin && (
          <span className="text-xs text-amber-700 bg-amber-50 px-2.5 py-1 rounded-md font-medium">
            Personel Salt Okunur
          </span>
        )}
      </div>

      {successMsg && (
        <div className="p-3 bg-emerald-50 border border-emerald-200 text-emerald-800 text-xs rounded-lg flex items-center gap-2">
          <CheckCircle2 className="w-4 h-4 text-emerald-600" />
          <span>{successMsg}</span>
        </div>
      )}

      {errorMsg && (
        <div className="p-3 bg-red-50 border border-red-200 text-red-800 text-xs rounded-lg flex items-center gap-2">
          <AlertCircle className="w-4 h-4 text-red-600" />
          <span>{errorMsg}</span>
        </div>
      )}

      <div className="space-y-2 max-h-60 overflow-y-auto pr-1">
        {allServices.length === 0 ? (
          <p className="text-sm text-gray-500 py-4 text-center">Henüz klinik hizmeti eklenmemiş.</p>
        ) : (
          allServices.map((service) => {
            const isChecked = selectedServiceIds.includes(service.id);
            return (
              <label
                key={service.id}
                className={`flex items-center justify-between p-3 border rounded-xl cursor-pointer transition-colors ${
                  isChecked ? 'bg-sky-50/60 border-sky-300' : 'bg-white border-gray-200 hover:bg-gray-50'
                } ${!isAdmin ? 'cursor-not-allowed opacity-90' : ''}`}
              >
                <div className="flex items-center gap-3">
                  <input
                    type="checkbox"
                    checked={isChecked}
                    onChange={() => handleToggle(service.id)}
                    disabled={!isAdmin}
                    className="w-4 h-4 text-sky-600 rounded border-gray-300 focus:ring-sky-500 disabled:cursor-not-allowed"
                  />
                  <div>
                    <p className="text-sm font-semibold text-gray-900">{service.name}</p>
                    <p className="text-xs text-gray-500">{service.duration_minutes} Dakika</p>
                  </div>
                </div>
                {!service.is_active && (
                  <span className="text-xs text-red-600 bg-red-50 px-2 py-0.5 rounded font-medium">Pasif Hizmet</span>
                )}
              </label>
            );
          })
        )}
      </div>

      {isAdmin && (
        <div className="pt-3 border-t border-gray-100 flex justify-end">
          <Button onClick={handleSave} isLoading={updateMutation.isPending} size="sm">
            Eşleştirmeleri Kaydet
          </Button>
        </div>
      )}
    </div>
  );
};

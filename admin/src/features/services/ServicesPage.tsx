import React, { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { Plus, Edit, Briefcase, Power, Clock } from 'lucide-react';
import { servicesApi } from '../../lib/api/servicesApi';
import { useAuth } from '../../lib/auth/AuthContext';
import { Table, Column } from '../../components/ui/Table';
import { Badge } from '../../components/ui/Badge';
import { Button } from '../../components/ui/Button';
import { ServiceFormModal } from './ServiceFormModal';
import { Service } from '../../types';

export const ServicesPage: React.FC = () => {
  const { role } = useAuth();
  const isAdmin = role === 'ADMIN';
  const queryClient = useQueryClient();

  const [formModalOpen, setFormModalOpen] = useState(false);
  const [selectedServiceForEdit, setSelectedServiceForEdit] = useState<Service | null>(null);

  const { data: services = [], isLoading, isError, error } = useQuery({
    queryKey: ['services'],
    queryFn: () => servicesApi.getServices(),
  });

  const toggleActiveMutation = useMutation({
    mutationFn: (srv: Service) => {
      if (srv.is_active) {
        return servicesApi.deactivateService(srv.id);
      } else {
        return servicesApi.updateService(srv.id, { is_active: true });
      }
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['services'] });
    },
  });

  const handleOpenCreate = () => {
    setSelectedServiceForEdit(null);
    setFormModalOpen(true);
  };

  const handleOpenEdit = (srv: Service) => {
    setSelectedServiceForEdit(srv);
    setFormModalOpen(true);
  };

  const columns: Column<Service>[] = [
    {
      key: 'name',
      header: 'Hizmet / Tedavi Adı',
      render: (item) => (
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 rounded-full bg-amber-50 text-amber-600 flex items-center justify-center font-bold text-sm">
            <Briefcase className="w-4 h-4" />
          </div>
          <div>
            <p className="font-semibold text-gray-900">{item.name}</p>
            {item.description && <p className="text-xs text-gray-500">{item.description}</p>}
          </div>
        </div>
      ),
    },
    {
      key: 'duration',
      header: 'Süre (Dakika)',
      render: (item) => (
        <div className="flex items-center gap-1.5 text-xs font-semibold text-gray-700">
          <Clock className="w-4 h-4 text-sky-600" />
          <span>{`${item.duration_minutes} Dk`}</span>
        </div>
      ),
    },
    {
      key: 'status',
      header: 'Durum',
      render: (item) => (
        <Badge variant={item.is_active ? 'success' : 'danger'}>
          {item.is_active ? 'Aktif Hizmet' : 'Pasif'}
        </Badge>
      ),
    },
    {
      key: 'actions',
      header: 'İşlemler',
      render: (item) => (
        <div className="flex items-center gap-2">
          {isAdmin ? (
            <>
              <Button variant="ghost" size="sm" onClick={() => handleOpenEdit(item)}>
                <Edit className="w-4 h-4 text-gray-600 mr-1" /> Düzenle
              </Button>

              <Button
                variant="ghost"
                size="sm"
                onClick={() => toggleActiveMutation.mutate(item)}
                isLoading={toggleActiveMutation.isPending}
                className={item.is_active ? 'text-red-600 hover:bg-red-50' : 'text-emerald-600 hover:bg-emerald-50'}
              >
                <Power className="w-4 h-4" />
              </Button>
            </>
          ) : (
            <span className="text-xs text-gray-400 font-medium">Görüntüleme Yetkisi</span>
          )}
        </div>
      ),
    },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Hizmet Kataloğu</h1>
          <p className="text-gray-500 text-sm mt-1">Klinikte sunulan diş tedavileri, randevu süreleri ve durumları.</p>
        </div>

        {isAdmin && (
          <Button onClick={handleOpenCreate}>
            <Plus className="w-4 h-4 mr-1.5" /> Yeni Hizmet Ekle
          </Button>
        )}
      </div>

      <Table
        columns={columns}
        data={services}
        isLoading={isLoading}
        error={isError ? (error as any)?.message || 'Hizmetler yüklenemedi.' : null}
        keyExtractor={(item) => item.id}
        emptyMessage="Sisteme kayıtlı hizmet bulunamadı."
      />

      <ServiceFormModal
        isOpen={formModalOpen}
        onClose={() => setFormModalOpen(false)}
        service={selectedServiceForEdit}
      />
    </div>
  );
};

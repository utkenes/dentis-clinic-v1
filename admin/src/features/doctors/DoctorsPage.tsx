import React, { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { Plus, Edit, Stethoscope, Power, Settings2 } from 'lucide-react';
import { doctorsApi } from '../../lib/api/doctorsApi';
import { useAuth } from '../../lib/auth/AuthContext';
import { Table, Column } from '../../components/ui/Table';
import { Badge } from '../../components/ui/Badge';
import { Button } from '../../components/ui/Button';
import { DoctorFormModal } from './DoctorFormModal';
import { DoctorDetailModal } from './DoctorDetailModal';
import { Doctor } from '../../types';

export const DoctorsPage: React.FC = () => {
  const { role } = useAuth();
  const isAdmin = role === 'ADMIN';
  const queryClient = useQueryClient();

  const [formModalOpen, setFormModalOpen] = useState(false);
  const [selectedDoctorForEdit, setSelectedDoctorForEdit] = useState<Doctor | null>(null);

  const [detailModalOpen, setDetailModalOpen] = useState(false);
  const [selectedDoctorForDetail, setSelectedDoctorForDetail] = useState<Doctor | null>(null);

  const { data: doctors = [], isLoading, isError, error } = useQuery({
    queryKey: ['doctors'],
    queryFn: () => doctorsApi.getDoctors(),
  });

  const toggleActiveMutation = useMutation({
    mutationFn: (doc: Doctor) => {
      if (doc.is_active) {
        return doctorsApi.deactivateDoctor(doc.id);
      } else {
        return doctorsApi.updateDoctor(doc.id, { is_active: true });
      }
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['doctors'] });
    },
  });

  const handleOpenCreate = () => {
    setSelectedDoctorForEdit(null);
    setFormModalOpen(true);
  };

  const handleOpenEdit = (doc: Doctor) => {
    setSelectedDoctorForEdit(doc);
    setFormModalOpen(true);
  };

  const handleOpenDetail = (doc: Doctor) => {
    setSelectedDoctorForDetail(doc);
    setDetailModalOpen(true);
  };

  const columns: Column<Doctor>[] = [
    {
      key: 'name',
      header: 'Doktor Adı & Soyadı',
      render: (item) => (
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 rounded-full bg-sky-100 text-sky-700 flex items-center justify-center font-bold text-sm">
            <Stethoscope className="w-4 h-4" />
          </div>
          <div>
            <p className="font-semibold text-gray-900">{`Dr. ${item.first_name} ${item.last_name}`}</p>
            <p className="text-xs text-gray-500">{item.specialty}</p>
          </div>
        </div>
      ),
    },
    {
      key: 'status',
      header: 'Kadro Durumu',
      render: (item) => (
        <Badge variant={item.is_active ? 'success' : 'danger'}>
          {item.is_active ? 'Aktif Kadro' : 'Pasif'}
        </Badge>
      ),
    },
    {
      key: 'actions',
      header: 'İşlemler',
      render: (item) => (
        <div className="flex items-center gap-2">
          <Button variant="ghost" size="sm" onClick={() => handleOpenDetail(item)}>
            <Settings2 className="w-4 h-4 mr-1 text-sky-600" /> Detay & Saatler
          </Button>

          {isAdmin && (
            <>
              <Button variant="ghost" size="sm" onClick={() => handleOpenEdit(item)}>
                <Edit className="w-4 h-4 text-gray-600" />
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
          )}
        </div>
      ),
    },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Doktor Yönetimi</h1>
          <p className="text-gray-500 text-sm mt-1">
            Klinik doktor kadrosu, hizmet tanımları, çalışma planı ve izin dönemleri.
          </p>
        </div>

        {isAdmin && (
          <Button onClick={handleOpenCreate}>
            <Plus className="w-4 h-4 mr-1.5" /> Yeni Doktor Ekle
          </Button>
        )}
      </div>

      <Table
        columns={columns}
        data={doctors}
        isLoading={isLoading}
        error={isError ? (error as any)?.message || 'Doktorlar yüklenemedi.' : null}
        keyExtractor={(item) => item.id}
        emptyMessage="Sisteme kayıtlı doktor bulunamadı."
      />

      {/* Form Modal (Create / Edit) */}
      <DoctorFormModal
        isOpen={formModalOpen}
        onClose={() => setFormModalOpen(false)}
        doctor={selectedDoctorForEdit}
      />

      {/* Detail Modal (Tabs for info, services, schedule, time-off) */}
      <DoctorDetailModal
        isOpen={detailModalOpen}
        onClose={() => setDetailModalOpen(false)}
        doctor={selectedDoctorForDetail}
      />
    </div>
  );
};

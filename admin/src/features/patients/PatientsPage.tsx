import React, { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Users, Phone, Mail, Calendar, SlidersHorizontal, Activity } from 'lucide-react';
import { patientsApi } from '../../lib/api/patientsApi';
import { Table, Column } from '../../components/ui/Table';
import { Badge } from '../../components/ui/Badge';
import { Button } from '../../components/ui/Button';
import { PatientPreferencesModal } from './PatientPreferencesModal';
import { ClinicalWorkspaceModal } from './ClinicalWorkspaceModal';
import { Patient } from '../../types';
import { formatDate } from '../../lib/utils/formatters';

export const PatientsPage: React.FC = () => {
  const [selectedPatientForPrefs, setSelectedPatientForPrefs] = useState<Patient | null>(null);
  const [selectedPatientForClinical, setSelectedPatientForClinical] = useState<Patient | null>(null);

  const { data: patients = [], isLoading, isError, error } = useQuery({
    queryKey: ['patients'],
    queryFn: () => patientsApi.getPatients(),
  });

  const columns: Column<Patient>[] = [
    {
      key: 'name',
      header: 'Hasta Adı Soyadı',
      render: (item) => (
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 rounded-full bg-emerald-100 text-emerald-800 flex items-center justify-center font-bold text-sm">
            <Users className="w-4 h-4" />
          </div>
          <div>
            <p className="font-semibold text-gray-900">{`${item.first_name} ${item.last_name}`}</p>
            <p className="text-xs text-gray-500">{`Kullanıcı #${item.user_id}`}</p>
          </div>
        </div>
      ),
    },
    {
      key: 'contact',
      header: 'İletişim Bilgileri',
      render: (item) => (
        <div className="space-y-0.5 text-xs text-gray-700">
          <div className="flex items-center gap-1.5 font-medium">
            <Phone className="w-3.5 h-3.5 text-sky-600" />
            <span>{item.phone}</span>
          </div>
          <div className="flex items-center gap-1.5 text-gray-500">
            <Mail className="w-3.5 h-3.5 text-gray-400" />
            <span>{item.email}</span>
          </div>
        </div>
      ),
    },
    {
      key: 'appointment_count',
      header: 'Toplam Randevu',
      render: (item) => (
        <Badge variant="info">
          {item.appointment_count} Randevu
        </Badge>
      ),
    },
    {
      key: 'created_at',
      header: 'Kayıt Tarihi',
      render: (item) => (
        <div className="flex items-center gap-1.5 text-xs text-gray-600 font-medium">
          <Calendar className="w-3.5 h-3.5 text-gray-400" />
          <span>{formatDate(item.created_at)}</span>
        </div>
      ),
    },
    {
      key: 'actions',
      header: 'İşlemler',
      render: (item) => (
        <div className="flex items-center gap-2">
          <Button
            variant="primary"
            size="sm"
            onClick={() => setSelectedPatientForClinical(item)}
            className="text-xs"
          >
            <Activity className="w-3.5 h-3.5 mr-1" /> Klinik Dosya
          </Button>

          <Button
            variant="ghost"
            size="sm"
            onClick={() => setSelectedPatientForPrefs(item)}
            className="text-xs"
          >
            <SlidersHorizontal className="w-3.5 h-3.5 mr-1 text-sky-600" /> Tercihler
          </Button>
        </div>
      ),
    },
  ];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Hasta Kayıtları</h1>
        <p className="text-gray-500 text-sm mt-1">Kliniğe kayıtlı tüm hasta profilleri, klinik diş şemaları, tedavi planları ve iletişim tercihleri.</p>
      </div>

      <Table
        columns={columns}
        data={patients}
        isLoading={isLoading}
        error={isError ? (error as any)?.message || 'Hastalar yüklenemedi.' : null}
        keyExtractor={(item) => item.id}
        emptyMessage="Kliniğe kayıtlı hasta bulunamadı."
      />

      <PatientPreferencesModal
        patient={selectedPatientForPrefs}
        isOpen={!!selectedPatientForPrefs}
        onClose={() => setSelectedPatientForPrefs(null)}
      />

      <ClinicalWorkspaceModal
        patient={selectedPatientForClinical}
        isOpen={!!selectedPatientForClinical}
        onClose={() => setSelectedPatientForClinical(null)}
      />
    </div>
  );
};

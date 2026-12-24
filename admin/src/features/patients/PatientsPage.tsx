import React, { useState, useEffect } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Users, Phone, Mail, Calendar, SlidersHorizontal, Activity, Search, X } from 'lucide-react';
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
  const [searchQuery, setSearchQuery] = useState('');
  const [debouncedSearch, setDebouncedSearch] = useState('');

  // 300ms Debounce
  useEffect(() => {
    const handler = setTimeout(() => {
      setDebouncedSearch(searchQuery);
    }, 300);
    return () => clearTimeout(handler);
  }, [searchQuery]);

  const { data: patients = [], isLoading, isError, error } = useQuery({
    queryKey: ['patients', debouncedSearch],
    queryFn: () => patientsApi.getPatients(debouncedSearch || undefined),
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
            <p className="text-xs text-gray-500">{`Hasta ID: #${item.id}`}</p>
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
            <span>{item.phone || '—'}</span>
          </div>
          <div className="flex items-center gap-1.5 text-gray-500">
            <Mail className="w-3.5 h-3.5 text-gray-400" />
            <span>{item.email || '—'}</span>
          </div>
        </div>
      ),
    },
    {
      key: 'appointment_count',
      header: 'Toplam Randevu',
      render: (item) => (
        <Badge variant="info">
          {item.appointment_count ?? 0} Randevu
        </Badge>
      ),
    },
    {
      key: 'created_at',
      header: 'Kayıt Tarihi',
      render: (item) => (
        <div className="flex items-center gap-1.5 text-xs text-gray-600 font-medium">
          <Calendar className="w-3.5 h-3.5 text-gray-400" />
          <span>{item.created_at ? formatDate(item.created_at) : '—'}</span>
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
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Hasta Kayıtları</h1>
          <p className="text-gray-500 text-sm mt-1">Kliniğe kayıtlı tüm hasta profilleri, klinik diş şemaları, tedavi planları ve iletişim tercihleri.</p>
        </div>

        {/* Debounced Search Box */}
        <div className="relative w-full md:w-80">
          <Search className="w-4 h-4 text-gray-400 absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            placeholder="Ad, soyad, telefon veya e-posta ara..."
            className="w-full pl-9 pr-8 py-2 bg-white border border-gray-300 rounded-lg text-sm focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
          />
          {searchQuery && (
            <button
              onClick={() => setSearchQuery('')}
              className="absolute right-2.5 top-1/2 -translate-y-1/2 text-gray-400 hover:text-gray-600"
            >
              <X className="w-4 h-4" />
            </button>
          )}
        </div>
      </div>

      <Table
        columns={columns}
        data={patients}
        isLoading={isLoading}
        error={isError ? (error as any)?.message || 'Hastalar yüklenemedi.' : null}
        keyExtractor={(item) => item.id}
        emptyMessage={debouncedSearch ? `"${debouncedSearch}" aramasına uygun hasta bulunamadı.` : "Kliniğe kayıtlı hasta bulunamadı."}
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


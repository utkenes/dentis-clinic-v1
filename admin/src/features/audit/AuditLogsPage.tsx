import React, { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Shield, Filter, Eye, FileText } from 'lucide-react';
import { auditApi } from '../../lib/api/auditApi';
import { Table, Column } from '../../components/ui/Table';
import { Badge } from '../../components/ui/Badge';
import { Button } from '../../components/ui/Button';
import { Select } from '../../components/ui/Select';
import { Modal } from '../../components/ui/Modal';
import { AuditLog } from '../../types';
import { formatDateTime } from '../../lib/utils/formatters';

export const AuditLogsPage: React.FC = () => {
  const [selectedAction, setSelectedAction] = useState<string>('');
  const [selectedEntityType, setSelectedEntityType] = useState<string>('');
  const [viewLog, setViewLog] = useState<AuditLog | null>(null);

  const { data: auditLogs = [], isLoading, isError, error } = useQuery({
    queryKey: ['audit-logs', selectedAction, selectedEntityType],
    queryFn: () =>
      auditApi.getAuditLogs({
        action: selectedAction || undefined,
        entity_type: selectedEntityType || undefined,
      }),
  });

  const getActionBadge = (action: string) => {
    if (action.includes('UPDATE')) return <Badge variant="info">{action}</Badge>;
    if (action.includes('CREATE')) return <Badge variant="success">{action}</Badge>;
    if (action.includes('CANCEL') || action.includes('DEACTIVATE') || action.includes('DELETE'))
      return <Badge variant="danger">{action}</Badge>;
    return <Badge variant="default">{action}</Badge>;
  };

  const columns: Column<AuditLog>[] = [
    {
      key: 'created_at',
      header: 'Zaman',
      render: (item) => <span className="text-xs font-medium text-gray-600">{formatDateTime(item.created_at)}</span>,
    },
    {
      key: 'actor',
      header: 'Eylemi Yapan',
      render: (item) => (
        <div>
          <p className="font-semibold text-gray-900 text-sm">
            {item.actor_user_id ? `Kullanıcı #${item.actor_user_id}` : 'Sistem'}
          </p>
          <Badge variant="default" className="text-xs mt-0.5">{item.actor_role}</Badge>
        </div>
      ),
    },
    {
      key: 'action',
      header: 'İşlem / Eylem',
      render: (item) => getActionBadge(item.action),
    },
    {
      key: 'entity',
      header: 'Etkilenen Varlık',
      render: (item) => (
        <span className="text-sm font-medium text-gray-700 capitalize">
          {item.entity_type} #{item.entity_id}
        </span>
      ),
    },
    {
      key: 'actions',
      header: 'Detay',
      render: (item) => (
        <Button variant="ghost" size="sm" onClick={() => setViewLog(item)}>
          <Eye className="w-4 h-4 mr-1 text-sky-600" /> İncele
        </Button>
      ),
    },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 flex items-center gap-2">
            <Shield className="w-6 h-6 text-sky-600" /> Klinik Denetim İzi (Audit Logs)
          </h1>
          <p className="text-gray-500 text-sm mt-1">
            Kritik klinik işlemlerinin, durum değişikliklerinin ve yönetim aksiyonlarının değişmez geçmiş kayıtları.
          </p>
        </div>
      </div>

      {/* Filters */}
      <div className="bg-white p-4 rounded-xl border border-gray-200 shadow-sm flex flex-col md:flex-row gap-4 items-center justify-between">
        <div className="flex items-center gap-2 text-sm font-semibold text-gray-700 w-full md:w-auto">
          <Filter className="w-4 h-4 text-sky-600" />
          <span>Filtrele:</span>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 w-full md:w-auto flex-1 max-w-2xl">
          <Select
            value={selectedAction}
            onChange={(e) => setSelectedAction(e.target.value)}
            placeholder="Tüm Eylemler"
            options={[
              { value: 'APPOINTMENT_STATUS_UPDATE', label: 'Randevu Durum Güncelleme' },
              { value: 'APPOINTMENT_CREATE', label: 'Randevu Oluşturma' },
              { value: 'APPOINTMENT_CANCEL', label: 'Randevu İptali' },
              { value: 'DOCTOR_CREATE', label: 'Doktor Ekleme' },
              { value: 'DOCTOR_UPDATE', label: 'Doktor Güncelleme' },
              { value: 'DOCTOR_DEACTIVATE', label: 'Doktor Pasife Alma' },
              { value: 'CLINIC_UPDATE', label: 'Klinik Profil Güncelleme' },
            ]}
          />

          <Select
            value={selectedEntityType}
            onChange={(e) => setSelectedEntityType(e.target.value)}
            placeholder="Tüm Varlık Türleri"
            options={[
              { value: 'appointment', label: 'Randevu (appointment)' },
              { value: 'doctor', label: 'Doktor (doctor)' },
              { value: 'service', label: 'Hizmet (service)' },
              { value: 'clinic', label: 'Klinik (clinic)' },
            ]}
          />
        </div>

        {(selectedAction || selectedEntityType) && (
          <Button
            variant="ghost"
            size="sm"
            onClick={() => {
              setSelectedAction('');
              setSelectedEntityType('');
            }}
          >
            Filtreleri Temizle
          </Button>
        )}
      </div>

      {/* Table */}
      <Table
        columns={columns}
        data={auditLogs}
        isLoading={isLoading}
        error={isError ? (error as any)?.message || 'Denetim kayıtları yüklenemedi.' : null}
        keyExtractor={(item) => item.id}
        emptyMessage="Herhangi bir denetim kaydı bulunamadı."
      />

      {/* Detail Modal */}
      <Modal
        isOpen={!!viewLog}
        onClose={() => setViewLog(null)}
        title="Denetim İzi Detayı"
        maxWidth="lg"
      >
        {viewLog && (
          <div className="space-y-6">
            <div className="grid grid-cols-2 gap-4 text-sm bg-gray-50 p-4 rounded-xl border border-gray-100">
              <div>
                <p className="text-xs text-gray-500 font-medium">Log ID</p>
                <p className="font-semibold text-gray-900 mt-0.5">#{viewLog.id}</p>
              </div>
              <div>
                <p className="text-xs text-gray-500 font-medium">Tarih / Zaman</p>
                <p className="font-semibold text-gray-900 mt-0.5">{formatDateTime(viewLog.created_at)}</p>
              </div>
              <div>
                <p className="text-xs text-gray-500 font-medium">Eylemi Yapan Kullanıcı</p>
                <p className="font-semibold text-gray-900 mt-0.5">
                  {viewLog.actor_user_id ? `ID #${viewLog.actor_user_id} (${viewLog.actor_role})` : `Sistem (${viewLog.actor_role})`}
                </p>
              </div>
              <div>
                <p className="text-xs text-gray-500 font-medium">Etkilenen Nesne</p>
                <p className="font-semibold text-gray-900 mt-0.5">
                  {viewLog.entity_type} #{viewLog.entity_id}
                </p>
              </div>
            </div>

            <div className="space-y-4">
              {viewLog.old_values && (
                <div>
                  <h4 className="text-xs font-bold text-gray-600 uppercase tracking-wider mb-1 flex items-center gap-1">
                    <FileText className="w-3.5 h-3.5 text-rose-500" /> Eski Değerler (Before)
                  </h4>
                  <pre className="p-3 bg-rose-50/50 border border-rose-100 rounded-xl text-xs font-mono text-rose-900 overflow-x-auto">
                    {JSON.stringify(viewLog.old_values, null, 2)}
                  </pre>
                </div>
              )}

              {viewLog.new_values && (
                <div>
                  <h4 className="text-xs font-bold text-gray-600 uppercase tracking-wider mb-1 flex items-center gap-1">
                    <FileText className="w-3.5 h-3.5 text-emerald-500" /> Yeni Değerler (After)
                  </h4>
                  <pre className="p-3 bg-emerald-50/50 border border-emerald-100 rounded-xl text-xs font-mono text-emerald-900 overflow-x-auto">
                    {JSON.stringify(viewLog.new_values, null, 2)}
                  </pre>
                </div>
              )}
            </div>

            <div className="pt-4 border-t border-gray-100 flex justify-end">
              <Button variant="secondary" onClick={() => setViewLog(null)}>
                Kapat
              </Button>
            </div>
          </div>
        )}
      </Modal>
    </div>
  );
};

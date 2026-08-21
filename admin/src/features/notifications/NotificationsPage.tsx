import React, { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { Bell, RefreshCw, AlertCircle, CheckCircle, Mail, MessageSquare, Smartphone } from 'lucide-react';
import { Card } from '../../components/ui/Card';
import { Badge } from '../../components/ui/Badge';
import { Button } from '../../components/ui/Button';
import { Select } from '../../components/ui/Select';
import { Spinner } from '../../components/ui/Spinner';
import { getAdminNotifications, retryNotification } from '../../lib/api/notifications';
import { Notification, NotificationChannel, NotificationStatus, UserRole } from '../../types';
import { useAuth } from '../../lib/auth/AuthContext';

export const NotificationsPage: React.FC = () => {
  const { role } = useAuth();
  const queryClient = useQueryClient();
  const [selectedChannel, setSelectedChannel] = useState<string>('ALL');
  const [selectedStatus, setSelectedStatus] = useState<string>('ALL');
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [successMessage, setSuccessMessage] = useState<string | null>(null);

  const filterChannel = selectedChannel !== 'ALL' ? (selectedChannel as NotificationChannel) : undefined;
  const filterStatus = selectedStatus !== 'ALL' ? (selectedStatus as NotificationStatus) : undefined;

  const { data: notifications = [], isLoading, isError, refetch } = useQuery({
    queryKey: ['admin-notifications', filterChannel, filterStatus],
    queryFn: () => getAdminNotifications({ channel: filterChannel, status: filterStatus }),
  });

  const retryMutation = useMutation({
    mutationFn: (id: number) => retryNotification(id),
    onSuccess: () => {
      setSuccessMessage('Bildirim yeniden deneme isteği başarıyla gönderildi.');
      setErrorMessage(null);
      queryClient.invalidateQueries({ queryKey: ['admin-notifications'] });
    },
    onError: (err: any) => {
      const msg = err.response?.data?.detail || 'Yeniden deneme sırasında bir hata oluştu.';
      setErrorMessage(msg);
      setSuccessMessage(null);
    },
  });

  const renderChannelIcon = (channel: NotificationChannel) => {
    switch (channel) {
      case NotificationChannel.EMAIL:
        return <Mail className="w-4 h-4 text-sky-600 inline mr-1" />;
      case NotificationChannel.SMS:
        return <Smartphone className="w-4 h-4 text-purple-600 inline mr-1" />;
      default:
        return <MessageSquare className="w-4 h-4 text-emerald-600 inline mr-1" />;
    }
  };

  const renderStatusBadge = (statusVal: NotificationStatus) => {
    switch (statusVal) {
      case NotificationStatus.SENT:
        return <Badge variant="success">SENT (Başarılı)</Badge>;
      case NotificationStatus.FAILED:
        return <Badge variant="danger">FAILED (Başarısız)</Badge>;
      case NotificationStatus.RETRYING:
        return <Badge variant="warning">RETRYING (Deneniyor)</Badge>;
      default:
        return <Badge variant="info">PENDING (Bekliyor)</Badge>;
    }
  };

  return (
    <div className="space-y-6 p-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 flex items-center gap-2">
            <Bell className="w-6 h-6 text-sky-600" />
            Bildirim Operasyonları
          </h1>
          <p className="text-sm text-gray-500 mt-1">
            Kliniğinize ait tüm hasta bildirim teslimat durumlarını inceleyin ve başarısız gönderimleri yeniden deneyin.
          </p>
        </div>
        <Button variant="outline" onClick={() => refetch()} className="flex items-center gap-2">
          <RefreshCw className="w-4 h-4" /> Yenile
        </Button>
      </div>

      {successMessage && (
        <div className="p-4 bg-emerald-50 border border-emerald-200 text-emerald-800 rounded-lg text-sm flex items-center gap-2">
          <CheckCircle className="w-5 h-5 text-emerald-600 flex-shrink-0" />
          <span>{successMessage}</span>
        </div>
      )}

      {errorMessage && (
        <div className="p-4 bg-red-50 border border-red-200 text-red-800 rounded-lg text-sm flex items-center gap-2">
          <AlertCircle className="w-5 h-5 text-red-600 flex-shrink-0" />
          <span>{errorMessage}</span>
        </div>
      )}

      <Card className="p-4">
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <div>
            <Select
              label="Kanal Filtresi"
              value={selectedChannel}
              onChange={(e) => setSelectedChannel(e.target.value)}
              options={[
                { value: 'ALL', label: 'Tüm Kanallar' },
                { value: NotificationChannel.IN_APP, label: 'IN_APP (Uygulama İçi)' },
                { value: NotificationChannel.EMAIL, label: 'EMAIL (E-Posta)' },
                { value: NotificationChannel.SMS, label: 'SMS (Kısa Mesaj)' },
              ]}
            />
          </div>
          <div>
            <Select
              label="Durum Filtresi"
              value={selectedStatus}
              onChange={(e) => setSelectedStatus(e.target.value)}
              options={[
                { value: 'ALL', label: 'Tüm Durumlar' },
                { value: NotificationStatus.SENT, label: 'SENT (Başarılı)' },
                { value: NotificationStatus.PENDING, label: 'PENDING (Bekliyor)' },
                { value: NotificationStatus.FAILED, label: 'FAILED (Başarısız)' },
                { value: NotificationStatus.RETRYING, label: 'RETRYING (Deneniyor)' },
              ]}
            />
          </div>
        </div>
      </Card>

      <Card>
        {isLoading ? (
          <div className="p-12 text-center">
            <Spinner size="lg" />
            <p className="mt-2 text-sm text-gray-500">Bildirimler yükleniyor...</p>
          </div>
        ) : isError ? (
          <div className="p-8 text-center text-red-600">
            <AlertCircle className="w-8 h-8 mx-auto mb-2" />
            <p className="text-sm font-medium">Bildirim geçmişi yüklenirken hata oluştu.</p>
          </div>
        ) : notifications.length === 0 ? (
          <div className="p-8 text-center text-gray-500">
            <Bell className="w-8 h-8 mx-auto mb-2 text-gray-400" />
            <p className="text-sm font-medium">Kriterlere uygun bildirim kaydı bulunamadı.</p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm text-gray-600">
              <thead className="bg-gray-50 text-xs uppercase text-gray-500 border-b border-gray-200">
                <tr>
                  <th className="px-4 py-3">ID</th>
                  <th className="px-4 py-3">Tarih</th>
                  <th className="px-4 py-3">Başlık & Mesaj</th>
                  <th className="px-4 py-3">Kanal</th>
                  <th className="px-4 py-3">Alıcı (Maskeli)</th>
                  <th className="px-4 py-3">Durum</th>
                  <th className="px-4 py-3">Deneme</th>
                  <th className="px-4 py-3">Hata Detayı</th>
                  <th className="px-4 py-3 text-right">İşlem</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {notifications.map((n: Notification) => (
                  <tr key={n.id} className="hover:bg-gray-50/50">
                    <td className="px-4 py-3 font-mono text-xs text-gray-500">#{n.id}</td>
                    <td className="px-4 py-3 text-xs text-gray-500 whitespace-nowrap">
                      {new Date(n.created_at).toLocaleString('tr-TR')}
                    </td>
                    <td className="px-4 py-3">
                      <p className="font-semibold text-gray-900">{n.title}</p>
                      <p className="text-xs text-gray-500 line-clamp-1">{n.body}</p>
                    </td>
                    <td className="px-4 py-3 font-medium text-xs whitespace-nowrap">
                      {renderChannelIcon(n.channel)}
                      {n.channel}
                    </td>
                    <td className="px-4 py-3 text-xs font-mono text-gray-600">
                      {n.masked_recipient || n.recipient || '-'}
                    </td>
                    <td className="px-4 py-3 whitespace-nowrap">{renderStatusBadge(n.status)}</td>
                    <td className="px-4 py-3 text-xs font-semibold text-center">{n.attempt_count}</td>
                    <td className="px-4 py-3 text-xs text-red-600 max-w-xs truncate">
                      {n.failure_reason || '-'}
                    </td>
                    <td className="px-4 py-3 text-right whitespace-nowrap">
                      {n.status !== NotificationStatus.SENT && role === UserRole.ADMIN && (
                        <Button
                          size="sm"
                          variant="outline"
                          isLoading={retryMutation.isPending && retryMutation.variables === n.id}
                          onClick={() => retryMutation.mutate(n.id)}
                          className="text-xs"
                        >
                          <RefreshCw className="w-3 h-3 mr-1" />
                          Yeniden Dene
                        </Button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>
    </div>
  );
};

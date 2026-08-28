import React, { useEffect, useState } from 'react';
import { AlertCircle, PlusCircle, XCircle } from 'lucide-react';
import { Card } from '../../components/ui/Card';
import { Badge } from '../../components/ui/Badge';
import { Button } from '../../components/ui/Button';
import { Input } from '../../components/ui/Input';
import { Modal } from '../../components/ui/Modal';
import { Spinner } from '../../components/ui/Spinner';
import { DoctorTimeOffRequest, TimeOffStatus } from '../../types';
import {
  getDoctorTimeOffRequests,
  createTimeOffRequest,
  cancelTimeOffRequest,
} from '../../lib/api/doctorPortalApi';

export const DoctorTimeOffPage: React.FC = () => {
  const [requests, setRequests] = useState<DoctorTimeOffRequest[]>([]);
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  const [isModalOpen, setIsModalOpen] = useState<boolean>(false);
  const [startAt, setStartAt] = useState<string>('');
  const [endAt, setEndAt] = useState<string>('');
  const [reason, setReason] = useState<string>('');
  const [isSubmitting, setIsSubmitting] = useState<boolean>(false);
  const [modalError, setModalError] = useState<string | null>(null);

  const fetchRequests = async () => {
    setIsLoading(true);
    setError(null);
    try {
      const data = await getDoctorTimeOffRequests();
      setRequests(data);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'İzin talepleri yüklenemedi.');
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchRequests();
  }, []);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!startAt || !endAt) return;

    setIsSubmitting(true);
    setModalError(null);

    try {
      await createTimeOffRequest({
        start_at: new Date(startAt).toISOString(),
        end_at: new Date(endAt).toISOString(),
        reason: reason.trim() || undefined,
      });
      setIsModalOpen(false);
      setStartAt('');
      setEndAt('');
      setReason('');
      await fetchRequests();
    } catch (err: any) {
      setModalError(err.response?.data?.detail || 'İzin talebi oluşturulamadı.');
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleCancel = async (id: number) => {
    if (!window.confirm('Bu izin talebini iptal etmek istediğinize emin misiniz?')) return;
    try {
      await cancelTimeOffRequest(id);
      await fetchRequests();
    } catch (err: any) {
      alert(err.response?.data?.detail || 'İzin talebi iptal edilemedi.');
    }
  };

  const getStatusBadge = (status: TimeOffStatus) => {
    switch (status) {
      case TimeOffStatus.APPROVED:
        return <Badge variant="success">Onaylandı (APPROVED)</Badge>;
      case TimeOffStatus.PENDING:
        return <Badge variant="warning">Beklemede (PENDING)</Badge>;
      case TimeOffStatus.REJECTED:
        return <Badge variant="danger">Reddedildi (REJECTED)</Badge>;
      case TimeOffStatus.CANCELLED:
        return <Badge variant="default">İptal Edildi (CANCELLED)</Badge>;
      default:
        return <Badge variant="default">{status}</Badge>;
    }
  };

  const formatDateTime = (iso: string) => {
    return new Date(iso).toLocaleString('tr-TR', {
      day: '2-digit',
      month: '2-digit',
      year: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    });
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">İzin Taleplerim (Time-Off)</h1>
          <p className="text-sm text-gray-500">
            Klinik yönetimine yeni izin talebi gönderin ve geçmiş izinlerinizi takip edin.
          </p>
        </div>
        <Button
          onClick={() => setIsModalOpen(true)}
          className="bg-emerald-600 hover:bg-emerald-700 text-white"
        >
          <PlusCircle className="w-4 h-4 mr-2" />
          İzin Talebi Oluştur
        </Button>
      </div>

      {isLoading ? (
        <div className="flex justify-center py-12">
          <Spinner size="lg" />
        </div>
      ) : error ? (
        <div className="p-4 bg-red-50 text-red-700 rounded-xl">{error}</div>
      ) : requests.length === 0 ? (
        <Card className="p-12 text-center text-gray-500">
          Henüz oluşturulmuş bir izin talebiniz bulunmamaktadır.
        </Card>
      ) : (
        <div className="space-y-4">
          {requests.map((req) => (
            <Card key={req.id} className="p-5 border border-gray-200">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
                <div className="space-y-1.5">
                  <div className="flex items-center gap-3">
                    {getStatusBadge(req.status)}
                    <span className="text-xs text-gray-500">
                      Oluşturulma: {req.created_at ? formatDateTime(req.created_at) : '-'}
                    </span>
                  </div>

                  <p className="text-sm font-bold text-gray-900 mt-1">
                    İzin Aralığı: {formatDateTime(req.start_datetime)} &mdash;{' '}
                    {formatDateTime(req.end_datetime)}
                  </p>

                  {req.reason && <p className="text-xs text-gray-600">Sebep: {req.reason}</p>}

                  {/* Overlapping Appointment Conflict Warning Banner */}
                  {req.affected_appointments_count > 0 && (
                    <div className="p-2.5 bg-amber-50 border border-amber-200 text-amber-800 text-xs rounded-lg flex items-center gap-2 mt-2">
                      <AlertCircle className="w-4 h-4 text-amber-600 flex-shrink-0" />
                      <span>
                        <strong>Uyarı:</strong> Bu izin dönemi ile çakışan{' '}
                        <strong>{req.affected_appointments_count} randevu</strong> bulunmaktadır.
                      </span>
                    </div>
                  )}

                  {req.status === TimeOffStatus.REJECTED && req.rejection_reason && (
                    <p className="text-xs text-rose-600 font-medium">
                      Red Sebebi: {req.rejection_reason}
                    </p>
                  )}
                </div>

                {req.status === TimeOffStatus.PENDING && (
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => handleCancel(req.id)}
                    className="text-rose-600 border-rose-200 hover:bg-rose-50 self-start sm:self-center"
                  >
                    <XCircle className="w-4 h-4 mr-1.5" />
                    Talebi İptal Et
                  </Button>
                )}
              </div>
            </Card>
          ))}
        </div>
      )}

      {/* Request Modal */}
      <Modal isOpen={isModalOpen} onClose={() => setIsModalOpen(false)} title="Yeni İzin Talebi">
        <form onSubmit={handleCreate} className="space-y-4">
          {modalError && (
            <div className="p-3 bg-red-50 text-red-700 text-sm rounded-lg flex items-center gap-2">
              <AlertCircle className="w-4 h-4" />
              <span>{modalError}</span>
            </div>
          )}

          <div>
            <label className="block text-xs font-semibold text-gray-700 mb-1">
              Başlangıç Tarihi ve Saati
            </label>
            <Input
              type="datetime-local"
              value={startAt}
              onChange={(e) => setStartAt(e.target.value)}
              required
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-gray-700 mb-1">
              Bitiş Tarihi ve Saati
            </label>
            <Input
              type="datetime-local"
              value={endAt}
              onChange={(e) => setEndAt(e.target.value)}
              required
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-gray-700 mb-1">
              İzin Nedeni (Opsiyonel)
            </label>
            <Input
              type="text"
              placeholder="Örn: Yıllık izin, kongre katılımı, kişisel mazeret..."
              value={reason}
              onChange={(e) => setReason(e.target.value)}
            />
          </div>

          <div className="p-3 bg-sky-50 border border-sky-200 rounded-lg text-xs text-sky-800 space-y-1">
            <p className="font-semibold">İzin Talebi Bilgilendirmesi:</p>
            <p>
              Talebiniz klinik yönetimi (Admin) tarafından incelenecek ve onaylandığında takviminizde
              ilgili zaman dilimleri randevu alımına kapatılacaktır.
            </p>
          </div>

          <div className="flex justify-end gap-2 pt-2 border-t">
            <Button
              type="button"
              variant="outline"
              onClick={() => setIsModalOpen(false)}
              disabled={isSubmitting}
            >
              İptal
            </Button>
            <Button
              type="submit"
              disabled={isSubmitting}
              className="bg-emerald-600 hover:bg-emerald-700 text-white"
            >
              {isSubmitting ? 'Gönderiliyor...' : 'Talebi Gönder'}
            </Button>
          </div>
        </form>
      </Modal>
    </div>
  );
};

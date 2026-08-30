import React, { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { doctorsApi } from '../../lib/api/doctorsApi';
import { useAuth } from '../../lib/auth/AuthContext';
import { Button } from '../../components/ui/Button';
import { Badge } from '../../components/ui/Badge';
import { Spinner } from '../../components/ui/Spinner';
import { formatDateTime } from '../../lib/utils/formatters';
import { DoctorTimeOffRequest } from '../../types';
import { CheckCircle2, XCircle, AlertCircle, CalendarOff } from 'lucide-react';

export interface DoctorTimeOffTabProps {
  doctorId: number;
}

export const DoctorTimeOffTab: React.FC<DoctorTimeOffTabProps> = ({ doctorId }) => {
  const { role } = useAuth();
  const isAdmin = role === 'ADMIN';
  const queryClient = useQueryClient();

  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [rejectingId, setRejectingId] = useState<number | null>(null);
  const [rejectionReason, setRejectionReason] = useState<string>('');

  const { data: timeOffList = [], isLoading } = useQuery({
    queryKey: ['admin-doctor-timeoff', doctorId],
    queryFn: () => doctorsApi.getDoctorTimeOffRequests(doctorId),
  });

  const reviewMutation = useMutation({
    mutationFn: ({ id, status, rejection_reason }: { id: number; status: string; rejection_reason?: string }) =>
      doctorsApi.reviewTimeOffRequest(id, { status, rejection_reason }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['admin-doctor-timeoff', doctorId] });
      setRejectingId(null);
      setRejectionReason('');
      setErrorMsg(null);
    },
    onError: (err: any) => {
      setErrorMsg(err.response?.data?.detail || 'İzin talebi güncellenirken hata oluştu.');
    },
  });

  const getStatusBadge = (statusVal: string) => {
    switch (statusVal) {
      case 'APPROVED':
        return <Badge variant="success">APPROVED (Onaylandı)</Badge>;
      case 'REJECTED':
        return <Badge variant="danger">REJECTED (Reddedildi)</Badge>;
      case 'CANCELLED':
        return <Badge variant="info">CANCELLED (İptal)</Badge>;
      default:
        return <Badge variant="warning">PENDING (Bekliyor)</Badge>;
    }
  };

  if (isLoading) {
    return (
      <div className="flex justify-center py-8">
        <Spinner />
      </div>
    );
  }

  return (
    <div className="space-y-4 py-2">
      {errorMsg && (
        <div className="p-3 bg-red-50 border border-red-200 text-red-800 text-xs rounded-lg flex items-center gap-2">
          <AlertCircle className="w-4 h-4 text-red-600 flex-shrink-0" />
          <span>{errorMsg}</span>
        </div>
      )}

      <div className="space-y-3">
        <div className="flex items-center justify-between">
          <p className="text-xs font-semibold text-gray-500 uppercase tracking-wider">İzin / Tatil Talepleri</p>
          <span className="text-xs font-bold text-sky-700 bg-sky-50 px-2 py-0.5 rounded-full">
            Toplam: {timeOffList.length}
          </span>
        </div>

        {timeOffList.length === 0 ? (
          <p className="text-sm text-gray-500 text-center py-6">Bu doktor için izin talebi bulunmuyor.</p>
        ) : (
          <div className="space-y-3">
            {timeOffList.map((item: DoctorTimeOffRequest) => (
              <div
                key={item.id}
                className="p-4 border border-gray-200 rounded-xl bg-white space-y-3 shadow-xs"
              >
                <div className="flex items-start justify-between">
                  <div className="flex items-start gap-3">
                    <div className="p-2 bg-amber-50 text-amber-600 rounded-lg mt-0.5">
                      <CalendarOff className="w-5 h-5" />
                    </div>
                    <div>
                      <p className="text-sm font-bold text-gray-900">
                        {formatDateTime(item.start_datetime)} &mdash; {formatDateTime(item.end_datetime)}
                      </p>
                      {item.reason && <p className="text-xs text-gray-600 mt-1">Sebep: {item.reason}</p>}
                      <div className="flex items-center gap-3 mt-2 text-xs text-gray-500">
                        {item.affected_appointments_count > 0 ? (
                          <span className="font-semibold text-amber-700 bg-amber-50 px-2 py-0.5 rounded">
                            ⚠ {item.affected_appointments_count} mevcut randevu ile çakışıyor
                          </span>
                        ) : (
                          <span className="text-emerald-700 bg-emerald-50 px-2 py-0.5 rounded">
                            ✓ Randevu çakışması yok
                          </span>
                        )}
                      </div>
                    </div>
                  </div>
                  <div>{getStatusBadge(item.status)}</div>
                </div>

                {item.rejection_reason && (
                  <p className="text-xs text-red-600 bg-red-50 p-2 rounded-lg">
                    Red Sebebi: {item.rejection_reason}
                  </p>
                )}

                {/* Admin Approval Actions for PENDING requests */}
                {isAdmin && item.status === 'PENDING' && (
                  <div className="pt-3 border-t flex items-center justify-end gap-2">
                    {rejectingId === item.id ? (
                      <div className="flex items-center gap-2 w-full">
                        <input
                          type="text"
                          placeholder="Red gerekçesini yazın..."
                          value={rejectionReason}
                          onChange={(e) => setRejectionReason(e.target.value)}
                          className="flex-1 px-3 py-1.5 border border-gray-300 rounded-lg text-xs"
                        />
                        <Button
                          size="sm"
                          variant="danger"
                          onClick={() =>
                            reviewMutation.mutate({
                              id: item.id,
                              status: 'REJECTED',
                              rejection_reason: rejectionReason,
                            })
                          }
                          isLoading={reviewMutation.isPending}
                        >
                          Reddi Onayla
                        </Button>
                        <Button size="sm" variant="ghost" onClick={() => setRejectingId(null)}>
                          İptal
                        </Button>
                      </div>
                    ) : (
                      <>
                        <Button
                          size="sm"
                          className="bg-emerald-600 hover:bg-emerald-700 text-white"
                          onClick={() => reviewMutation.mutate({ id: item.id, status: 'APPROVED' })}
                          isLoading={reviewMutation.isPending}
                        >
                          <CheckCircle2 className="w-4 h-4 mr-1" /> Onayla
                        </Button>
                        <Button
                          size="sm"
                          variant="danger"
                          onClick={() => setRejectingId(item.id)}
                        >
                          <XCircle className="w-4 h-4 mr-1" /> Reddet
                        </Button>
                      </>
                    )}
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};

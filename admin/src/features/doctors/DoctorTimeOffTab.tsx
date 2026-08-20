import React, { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { schedulesApi } from '../../lib/api/schedulesApi';
import { useAuth } from '../../lib/auth/AuthContext';
import { Button } from '../../components/ui/Button';
import { Input } from '../../components/ui/Input';
import { Spinner } from '../../components/ui/Spinner';
import { formatDateTime } from '../../lib/utils/formatters';
import { Trash2, Plus, AlertCircle, CalendarOff } from 'lucide-react';

export interface DoctorTimeOffTabProps {
  doctorId: number;
}

export const DoctorTimeOffTab: React.FC<DoctorTimeOffTabProps> = ({ doctorId }) => {
  const { role } = useAuth();
  const isAdmin = role === 'ADMIN';
  const queryClient = useQueryClient();

  const [startDatetime, setStartDatetime] = useState<string>('');
  const [endDatetime, setEndDatetime] = useState<string>('');
  const [reason, setReason] = useState<string>('');
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const { data: timeOffList = [], isLoading } = useQuery({
    queryKey: ['doctor-timeoff', doctorId],
    queryFn: () => schedulesApi.getDoctorTimeOff(doctorId),
  });

  const addMutation = useMutation({
    mutationFn: () =>
      schedulesApi.createTimeOff(doctorId, {
        start_datetime: startDatetime,
        end_datetime: endDatetime,
        reason: reason || undefined,
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['doctor-timeoff', doctorId] });
      setStartDatetime('');
      setEndDatetime('');
      setReason('');
      setErrorMsg(null);
    },
    onError: (err: any) => {
      const msg = err.response?.data?.detail || 'İzin dönemi eklenirken bir hata oluştu.';
      setErrorMsg(msg);
    },
  });

  const deleteMutation = useMutation({
    mutationFn: (timeOffId: number) => schedulesApi.deleteTimeOff(timeOffId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['doctor-timeoff', doctorId] });
    },
    onError: (err: any) => {
      setErrorMsg(err.response?.data?.detail || 'İzin kaydı silinemedi.');
    },
  });

  const handleAdd = (e: React.FormEvent) => {
    e.preventDefault();
    if (!isAdmin) return;
    if (!startDatetime || !endDatetime) {
      setErrorMsg('Başlangıç ve bitiş tarihlerini giriniz.');
      return;
    }
    setErrorMsg(null);
    addMutation.mutate();
  };

  if (isLoading) {
    return (
      <div className="flex justify-center py-8">
        <Spinner />
      </div>
    );
  }

  return (
    <div className="space-y-6 py-2">
      {isAdmin && (
        <form onSubmit={handleAdd} className="bg-gray-50 p-4 rounded-xl border border-gray-200 space-y-3">
          <p className="text-xs font-semibold text-gray-700 uppercase tracking-wider">İzin / Tatil Dönemi Ekle</p>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <Input
              label="Başlangıç Tarihi & Saati"
              type="datetime-local"
              value={startDatetime}
              onChange={(e) => setStartDatetime(e.target.value)}
              required
            />
            <Input
              label="Bitiş Tarihi & Saati"
              type="datetime-local"
              value={endDatetime}
              onChange={(e) => setEndDatetime(e.target.value)}
              required
            />
          </div>
          <Input
            label="İzin Nedeni / Not"
            type="text"
            value={reason}
            onChange={(e) => setReason(e.target.value)}
            placeholder="Örn: Yıllık İzin / Kongre Katılımı"
          />
          <div className="flex justify-end">
            <Button type="submit" size="sm" isLoading={addMutation.isPending}>
              <Plus className="w-4 h-4 mr-1" /> İzin Ekle
            </Button>
          </div>
        </form>
      )}

      {errorMsg && (
        <div className="p-3 bg-red-50 border border-red-200 text-red-800 text-xs rounded-lg flex items-center gap-2">
          <AlertCircle className="w-4 h-4 text-red-600 flex-shrink-0" />
          <span>{errorMsg}</span>
        </div>
      )}

      <div className="space-y-3">
        <p className="text-xs font-semibold text-gray-500 uppercase tracking-wider">Tanımlı İzin Dönemleri</p>

        {timeOffList.length === 0 ? (
          <p className="text-sm text-gray-500 text-center py-6">Bu doktor için izin kaydı bulunmuyor.</p>
        ) : (
          <div className="grid grid-cols-1 gap-2">
            {timeOffList.map((item) => (
              <div
                key={item.id}
                className="flex items-center justify-between p-3 border border-gray-200 rounded-xl bg-white hover:bg-gray-50 transition-colors"
              >
                <div className="flex items-start gap-3">
                  <div className="p-2 bg-amber-50 text-amber-600 rounded-lg mt-0.5">
                    <CalendarOff className="w-4 h-4" />
                  </div>
                  <div>
                    <p className="text-sm font-semibold text-gray-900">
                      {`${formatDateTime(item.start_datetime)} - ${formatDateTime(item.end_datetime)}`}
                    </p>
                    {item.reason && <p className="text-xs text-gray-600 mt-0.5">{item.reason}</p>}
                  </div>
                </div>

                {isAdmin && (
                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={() => deleteMutation.mutate(item.id)}
                    isLoading={deleteMutation.isPending}
                    className="text-red-600 hover:text-red-700 hover:bg-red-50"
                  >
                    <Trash2 className="w-4 h-4" />
                  </Button>
                )}
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};

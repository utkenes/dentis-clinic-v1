import React, { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { schedulesApi } from '../../lib/api/schedulesApi';
import { useAuth } from '../../lib/auth/AuthContext';
import { Button } from '../../components/ui/Button';
import { Select } from '../../components/ui/Select';
import { Input } from '../../components/ui/Input';
import { Spinner } from '../../components/ui/Spinner';
import { DAYS_TR, formatTime } from '../../lib/utils/formatters';
import { Trash2, Plus, AlertCircle, Clock } from 'lucide-react';

export interface DoctorScheduleTabProps {
  doctorId: number;
}

export const DoctorScheduleTab: React.FC<DoctorScheduleTabProps> = ({ doctorId }) => {
  const { role } = useAuth();
  const isAdmin = role === 'ADMIN';
  const queryClient = useQueryClient();

  const [dayOfWeek, setDayOfWeek] = useState<string>('0');
  const [startTime, setStartTime] = useState<string>('09:00');
  const [endTime, setEndTime] = useState<string>('17:00');
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const { data: schedules = [], isLoading } = useQuery({
    queryKey: ['doctor-schedules', doctorId],
    queryFn: () => schedulesApi.getDoctorSchedules(doctorId),
  });

  const addMutation = useMutation({
    mutationFn: () =>
      schedulesApi.createSchedule(doctorId, {
        day_of_week: parseInt(dayOfWeek, 10),
        start_time: startTime,
        end_time: endTime,
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['doctor-schedules', doctorId] });
      setErrorMsg(null);
    },
    onError: (err: any) => {
      const msg = err.response?.data?.detail || 'Çalışma saati eklenirken hata oluştu.';
      setErrorMsg(msg);
    },
  });

  const deleteMutation = useMutation({
    mutationFn: (scheduleId: number) => schedulesApi.deleteSchedule(scheduleId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['doctor-schedules', doctorId] });
    },
    onError: (err: any) => {
      setErrorMsg(err.response?.data?.detail || 'Silme işlemi başarısız.');
    },
  });

  const handleAdd = (e: React.FormEvent) => {
    e.preventDefault();
    if (!isAdmin) return;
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
      {/* Add Schedule Block Form for ADMIN */}
      {isAdmin && (
        <form onSubmit={handleAdd} className="bg-gray-50 p-4 rounded-xl border border-gray-200 space-y-3">
          <p className="text-xs font-semibold text-gray-700 uppercase tracking-wider">Çalışma Bloğu Ekle</p>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
            <Select
              label="Gün"
              value={dayOfWeek}
              onChange={(e) => setDayOfWeek(e.target.value)}
              options={DAYS_TR.map((day, idx) => ({ value: idx, label: day }))}
            />
            <Input
              label="Başlangıç Saat"
              type="time"
              value={startTime}
              onChange={(e) => setStartTime(e.target.value)}
              required
            />
            <Input
              label="Bitiş Saat"
              type="time"
              value={endTime}
              onChange={(e) => setEndTime(e.target.value)}
              required
            />
          </div>
          <div className="flex justify-end">
            <Button type="submit" size="sm" isLoading={addMutation.isPending}>
              <Plus className="w-4 h-4 mr-1" /> Blok Ekle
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

      {/* Schedules List */}
      <div className="space-y-3">
        <p className="text-xs font-semibold text-gray-500 uppercase tracking-wider">Haftalık Çalışma Planı</p>

        {schedules.length === 0 ? (
          <p className="text-sm text-gray-500 text-center py-6">Bu doktor için tanımlanmış çalışma saati yok.</p>
        ) : (
          <div className="grid grid-cols-1 gap-2">
            {schedules.map((sch) => (
              <div
                key={sch.id}
                className="flex items-center justify-between p-3 border border-gray-200 rounded-xl bg-white hover:bg-gray-50 transition-colors"
              >
                <div className="flex items-center gap-3">
                  <div className="p-2 bg-sky-50 text-sky-600 rounded-lg">
                    <Clock className="w-4 h-4" />
                  </div>
                  <div>
                    <p className="text-sm font-semibold text-gray-900">{DAYS_TR[sch.day_of_week]}</p>
                    <p className="text-xs text-gray-600">{`${formatTime(sch.start_time)} - ${formatTime(sch.end_time)}`}</p>
                  </div>
                </div>

                {isAdmin && (
                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={() => deleteMutation.mutate(sch.id)}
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

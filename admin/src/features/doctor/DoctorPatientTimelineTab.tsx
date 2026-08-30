import React, { useEffect, useState } from 'react';
import { Calendar, FileText, Image as ImageIcon, Activity, FileCheck, Clock } from 'lucide-react';
import { Card } from '../../components/ui/Card';
import { Spinner } from '../../components/ui/Spinner';
import { TimelineEvent } from '../../types';
import { getDoctorPatientTimeline } from '../../lib/api/phase13Api';

interface DoctorPatientTimelineTabProps {
  patientId: number;
}

export const DoctorPatientTimelineTab: React.FC<DoctorPatientTimelineTabProps> = ({ patientId }) => {
  const [events, setEvents] = useState<TimelineEvent[]>([]);
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!patientId) return;
    setIsLoading(true);
    setError(null);
    getDoctorPatientTimeline(patientId)
      .then(setEvents)
      .catch((err) => setError(err.response?.data?.detail || 'Zaman tüneli yüklenemedi.'))
      .finally(() => setIsLoading(false));
  }, [patientId]);

  const getEventIcon = (type: string) => {
    switch (type) {
      case 'APPOINTMENT':
        return <Calendar className="w-4 h-4 text-sky-600" />;
      case 'INTAKE':
        return <FileText className="w-4 h-4 text-indigo-600" />;
      case 'DOCUMENT':
        return <ImageIcon className="w-4 h-4 text-emerald-600" />;
      case 'PROCEDURE':
        return <Activity className="w-4 h-4 text-rose-600" />;
      case 'CONSENT':
        return <FileCheck className="w-4 h-4 text-amber-600" />;
      default:
        return <Clock className="w-4 h-4 text-gray-500" />;
    }
  };

  if (isLoading) {
    return (
      <div className="flex justify-center py-8">
        <Spinner />
      </div>
    );
  }

  if (error) {
    return <div className="p-4 bg-red-50 text-red-700 text-sm rounded-lg">{error}</div>;
  }

  if (events.length === 0) {
    return <div className="p-8 text-center text-sm text-gray-500">Kayıtlı klinik zaman tüneli verisi bulunmamaktadır.</div>;
  }

  return (
    <div className="space-y-4 py-2">
      <h3 className="text-sm font-bold text-gray-900 flex items-center gap-2">
        <Clock className="w-4 h-4 text-sky-600" />
        Birleşik Klinik Zaman Tüneli ({events.length} Olay)
      </h3>

      <div className="relative border-l-2 border-sky-100 ml-4 space-y-4">
        {events.map((evt) => (
          <div key={evt.id} className="relative pl-6">
            <div className="absolute -left-[17px] top-1 p-1.5 bg-white border border-sky-200 rounded-full shadow-xs">
              {getEventIcon(evt.event_type)}
            </div>

            <Card className="p-3.5 bg-white border hover:shadow-xs transition-shadow text-xs space-y-1">
              <div className="flex justify-between items-center">
                <span className="font-bold text-gray-900">{evt.title}</span>
                <span className="text-[11px] text-gray-400">
                  {new Date(evt.timestamp || evt.event_date || '').toLocaleString('tr-TR')}
                </span>
              </div>
              {evt.description && <p className="text-gray-600">{evt.description}</p>}
            </Card>
          </div>
        ))}
      </div>
    </div>
  );
};

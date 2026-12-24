import React, { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Calendar as CalendarIcon, ChevronLeft, ChevronRight, Clock, Stethoscope, MapPin, Activity } from 'lucide-react';
import { appointmentsApi } from '../../lib/api/appointmentsApi';
import { Button } from '../../components/ui/Button';
import { Badge } from '../../components/ui/Badge';
import { Modal } from '../../components/ui/Modal';

type CalendarView = 'DAY' | 'WEEK' | 'MONTH';

interface CalendarEvent {
  id: number;
  clinic_id: number;
  patient_id: number;
  patient_name: string;
  doctor_id: number;
  doctor_name: string;
  service_id: number;
  service_name: string;
  room_id?: number;
  room_name?: string;
  start: string;
  end: string;
  status: string;
}

const STATUS_LABELS: Record<string, string> = {
  PENDING: 'Bekliyor',
  CONFIRMED: 'Onaylandı',
  ARRIVED: 'Geldi',
  WAITING: 'Bekleme Odasında',
  IN_TREATMENT: 'İşlemde',
  COMPLETED: 'Tamamlandı',
  CANCELLED: 'İptal',
  NO_SHOW: 'Gelmedi',
};

const STATUS_BADGE_VARIANTS: Record<string, 'default' | 'success' | 'warning' | 'danger' | 'info'> = {
  PENDING: 'warning',
  CONFIRMED: 'info',
  ARRIVED: 'info',
  WAITING: 'warning',
  IN_TREATMENT: 'success',
  COMPLETED: 'success',
  CANCELLED: 'danger',
  NO_SHOW: 'danger',
};

export const DoctorCalendarPage: React.FC = () => {
  const [view, setView] = useState<CalendarView>('WEEK');
  const [currentDate, setCurrentDate] = useState<Date>(new Date());
  const [selectedEvent, setSelectedEvent] = useState<CalendarEvent | null>(null);

  const getRange = () => {
    const start = new Date(currentDate);
    const end = new Date(currentDate);

    if (view === 'DAY') {
      start.setHours(0, 0, 0, 0);
      end.setHours(23, 59, 59, 999);
    } else if (view === 'WEEK') {
      const dayOfWeek = start.getDay();
      const diffToMon = (dayOfWeek === 0 ? -6 : 1) - dayOfWeek;
      start.setDate(start.getDate() + diffToMon);
      start.setHours(0, 0, 0, 0);
      end.setDate(start.getDate() + 6);
      end.setHours(23, 59, 59, 999);
    } else {
      start.setDate(1);
      start.setHours(0, 0, 0, 0);
      end.setMonth(end.getMonth() + 1, 0);
      end.setHours(23, 59, 59, 999);
    }

    return {
      startStr: start.toISOString(),
      endStr: end.toISOString(),
    };
  };

  const { startStr, endStr } = getRange();

  const { data: events = [], isLoading } = useQuery<CalendarEvent[]>({
    queryKey: ['doctor-calendar-events', startStr, endStr],
    queryFn: () => appointmentsApi.getDoctorCalendarEvents({ start: startStr, end: endStr }),
  });

  const handleToday = () => setCurrentDate(new Date());
  const handlePrev = () => {
    const next = new Date(currentDate);
    if (view === 'DAY') next.setDate(next.getDate() - 1);
    else if (view === 'WEEK') next.setDate(next.getDate() - 7);
    else next.setMonth(next.getMonth() - 1);
    setCurrentDate(next);
  };
  const handleNext = () => {
    const next = new Date(currentDate);
    if (view === 'DAY') next.setDate(next.getDate() + 1);
    else if (view === 'WEEK') next.setDate(next.getDate() + 7);
    else next.setMonth(next.getMonth() + 1);
    setCurrentDate(next);
  };

  const getWeekDays = () => {
    const start = new Date(currentDate);
    const dayOfWeek = start.getDay();
    const diffToMon = (dayOfWeek === 0 ? -6 : 1) - dayOfWeek;
    start.setDate(start.getDate() + diffToMon);

    const days = [];
    for (let i = 0; i < 7; i++) {
      const d = new Date(start);
      d.setDate(d.getDate() + i);
      days.push(d);
    }
    return days;
  };

  const weekDays = getWeekDays();
  const timeSlots = ['09:00', '10:00', '11:00', '12:00', '13:00', '14:00', '15:00', '16:00', '17:00'];

  return (
    <div className="space-y-6">
      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4 bg-white p-4 rounded-xl border border-gray-200 shadow-sm">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-lg bg-emerald-50 text-emerald-600 flex items-center justify-center font-bold">
            <CalendarIcon className="w-5 h-5" />
          </div>
          <div>
            <h1 className="text-xl font-bold text-gray-900">Randevu Takvimim</h1>
            <p className="text-xs text-gray-500">Kişisel hasta randevu takviminizi ve klinik programınızı inceleyin.</p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <div className="flex items-center bg-gray-100 p-1 rounded-lg">
            <button
              onClick={() => setView('DAY')}
              className={`px-3 py-1.5 text-xs font-semibold rounded-md transition-colors ${
                view === 'DAY' ? 'bg-white text-gray-900 shadow-sm' : 'text-gray-600 hover:text-gray-900'
              }`}
            >
              Günlük
            </button>
            <button
              onClick={() => setView('WEEK')}
              className={`px-3 py-1.5 text-xs font-semibold rounded-md transition-colors ${
                view === 'WEEK' ? 'bg-white text-gray-900 shadow-sm' : 'text-gray-600 hover:text-gray-900'
              }`}
            >
              Haftalık
            </button>
            <button
              onClick={() => setView('MONTH')}
              className={`px-3 py-1.5 text-xs font-semibold rounded-md transition-colors ${
                view === 'MONTH' ? 'bg-white text-gray-900 shadow-sm' : 'text-gray-600 hover:text-gray-900'
              }`}
            >
              Aylık
            </button>
          </div>

          <div className="flex items-center gap-1 border-l border-gray-200 pl-2">
            <Button variant="outline" size="sm" onClick={handleToday} className="text-xs">
              Bugün
            </Button>
            <button onClick={handlePrev} className="p-1.5 rounded-lg border border-gray-200 hover:bg-gray-50">
              <ChevronLeft className="w-4 h-4 text-gray-600" />
            </button>
            <button onClick={handleNext} className="p-1.5 rounded-lg border border-gray-200 hover:bg-gray-50">
              <ChevronRight className="w-4 h-4 text-gray-600" />
            </button>
          </div>

          <span className="text-xs font-semibold text-gray-700 ml-2">
            {currentDate.toLocaleDateString('tr-TR', { month: 'long', year: 'numeric' })}
          </span>
        </div>
      </div>

      <div className="bg-white rounded-xl border border-gray-200 shadow-sm overflow-x-auto">
        {isLoading ? (
          <div className="p-12 text-center text-sm text-gray-500">Randevularınız yükleniyor...</div>
        ) : view === 'WEEK' ? (
          <div className="min-w-[800px]">
            <div className="grid grid-cols-8 border-b border-gray-200 bg-gray-50 text-xs font-semibold text-gray-600">
              <div className="p-3 text-center border-r border-gray-200">Saat</div>
              {weekDays.map((day, idx) => (
                <div
                  key={idx}
                  className={`p-3 text-center border-r border-gray-200 ${
                    day.toDateString() === new Date().toDateString() ? 'bg-emerald-50 text-emerald-800 font-bold' : ''
                  }`}
                >
                  <div>{day.toLocaleDateString('tr-TR', { weekday: 'short' })}</div>
                  <div className="text-sm font-bold mt-0.5">{day.getDate()}</div>
                </div>
              ))}
            </div>

            {timeSlots.map((slotTime) => (
              <div key={slotTime} className="grid grid-cols-8 border-b border-gray-100 text-xs min-h-[80px]">
                <div className="p-2 text-center text-gray-400 font-medium border-r border-gray-200 bg-gray-50/50 flex items-center justify-center">
                  {slotTime}
                </div>
                {weekDays.map((day, dIdx) => {
                  const dayDateStr = day.toISOString().split('T')[0];
                  const slotEvents = events.filter((ev) => {
                    const evDate = ev.start.split('T')[0];
                    const evHour = ev.start.includes('T') ? ev.start.split('T')[1].substring(0, 2) : '00';
                    return evDate === dayDateStr && evHour === slotTime.substring(0, 2);
                  });

                  return (
                    <div key={dIdx} className="p-1.5 border-r border-gray-100 relative">
                      <div className="space-y-1">
                        {slotEvents.map((ev) => (
                          <div
                            key={ev.id}
                            onClick={() => setSelectedEvent(ev)}
                            className="p-2 rounded-lg border border-l-4 border-l-emerald-600 shadow-xs cursor-pointer text-xs bg-emerald-50 border-emerald-300 text-emerald-950 transition-all hover:scale-[1.02] overflow-hidden"
                          >
                            <div className="font-bold truncate text-[11px] sm:text-xs">{ev.patient_name}</div>
                            <div className="text-[10px] sm:text-[11px] opacity-80 truncate">{ev.service_name}</div>
                            <div className="flex flex-col sm:flex-row sm:items-center justify-between text-[10px] mt-1 pt-1 border-t border-black/5 gap-1 overflow-hidden">
                              <span className="font-medium truncate max-w-full">{ev.room_name || 'Koltuk yok'}</span>
                              <Badge variant={STATUS_BADGE_VARIANTS[ev.status] || 'default'} className="text-[9px] px-1 py-0 font-normal truncate max-w-fit self-start sm:self-auto shrink-0">
                                {STATUS_LABELS[ev.status] || ev.status}
                              </Badge>
                            </div>
                          </div>
                        ))}

                      </div>
                    </div>
                  );
                })}
              </div>
            ))}
          </div>
        ) : (
          <div className="p-6">
            <h2 className="text-base font-semibold text-gray-900 mb-4">
              {currentDate.toLocaleDateString('tr-TR', { day: 'numeric', month: 'long', year: 'numeric' })} Randevu Listesi
            </h2>
            {events.length === 0 ? (
              <div className="p-8 text-center text-sm text-gray-500 bg-gray-50 rounded-lg border border-dashed border-gray-200">
                Bu tarihte randevunuz bulunmamaktadır.
              </div>
            ) : (
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                {events.map((ev) => (
                  <div
                    key={ev.id}
                    onClick={() => setSelectedEvent(ev)}
                    className="p-4 rounded-xl border border-gray-200 bg-white hover:border-emerald-300 hover:shadow-md transition-all cursor-pointer space-y-2"
                  >
                    <div className="flex items-center justify-between">
                      <span className="font-bold text-gray-900 text-sm">{ev.patient_name}</span>
                      <Badge variant={STATUS_BADGE_VARIANTS[ev.status] || 'default'}>
                        {STATUS_LABELS[ev.status] || ev.status}
                      </Badge>
                    </div>
                    <div className="text-xs text-gray-600 space-y-1">
                      <div className="flex items-center gap-1.5">
                        <Clock className="w-3.5 h-3.5 text-gray-400" />
                        <span>{new Date(ev.start).toLocaleTimeString('tr-TR', { hour: '2-digit', minute: '2-digit' })}</span>
                      </div>
                      <div className="flex items-center gap-1.5">
                        <Stethoscope className="w-3.5 h-3.5 text-gray-400" />
                        <span>{ev.service_name}</span>
                      </div>
                      {ev.room_name && (
                        <div className="flex items-center gap-1.5 font-medium text-emerald-700">
                          <MapPin className="w-3.5 h-3.5" />
                          <span>{ev.room_name}</span>
                        </div>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}
      </div>

      {selectedEvent && (
        <Modal
          isOpen={!!selectedEvent}
          onClose={() => setSelectedEvent(null)}
          title="Hasta ve Randevu Detayı"
        >
          <div className="space-y-4 text-sm">
            <div className="p-3.5 bg-emerald-50/50 rounded-xl border border-emerald-200 space-y-2">
              <div className="flex items-center justify-between">
                <span className="font-bold text-base text-gray-900">{selectedEvent.patient_name}</span>
                <Badge variant={STATUS_BADGE_VARIANTS[selectedEvent.status] || 'default'}>
                  {STATUS_LABELS[selectedEvent.status] || selectedEvent.status}
                </Badge>
              </div>
              <div className="grid grid-cols-2 gap-2 text-xs text-gray-600 pt-2 border-t border-emerald-200/50">
                <div><span className="font-semibold">Hizmet:</span> {selectedEvent.service_name}</div>
                <div><span className="font-semibold">Saat:</span> {new Date(selectedEvent.start).toLocaleTimeString('tr-TR', { hour: '2-digit', minute: '2-digit' })}</div>
                <div><span className="font-semibold">Oda/Koltuk:</span> {selectedEvent.room_name || 'Atanmamış'}</div>
              </div>
            </div>

            <div className="pt-4 border-t border-gray-200 flex justify-end gap-2">
              <Button
                variant="primary"
                size="sm"
                onClick={() => {
                  window.location.href = `/doctor/patients/${selectedEvent.patient_id}`;
                }}
              >
                <Activity className="w-4 h-4 mr-1" /> Klinik Çalışma Alanına Git
              </Button>
            </div>
          </div>
        </Modal>
      )}
    </div>
  );
};

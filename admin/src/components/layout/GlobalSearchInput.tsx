import React, { useState, useEffect, useRef } from 'react';
import { Search, User, Calendar, Clock, ChevronRight, Loader2 } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import api from '../../lib/api/axios';
import { GlobalSearchResponse, GlobalSearchResultItem } from '../../types';


export const GlobalSearchInput: React.FC = () => {
  const [query, setQuery] = useState('');
  const [results, setResults] = useState<GlobalSearchResultItem[]>([]);
  const [loading, setLoading] = useState(false);
  const [isOpen, setIsOpen] = useState(false);
  const navigate = useNavigate();
  const wrapperRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const handleClickOutside = (e: MouseEvent) => {
      if (wrapperRef.current && !wrapperRef.current.contains(e.target as Node)) {
        setIsOpen(false);
      }
    };
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  useEffect(() => {
    if (query.trim().length < 2) {
      setResults([]);
      setIsOpen(false);
      return;
    }

    const timer = setTimeout(async () => {
      setLoading(true);
      try {
        const res = await api.get<GlobalSearchResponse>(`/admin/search?q=${encodeURIComponent(query.trim())}`);
        setResults(res.data.items);
        setIsOpen(true);
      } catch (err) {
        setResults([]);
      } finally {
        setLoading(false);
      }
    }, 300);

    return () => clearTimeout(timer);
  }, [query]);

  const handleSelectPatient = (patientId: number) => {
    setIsOpen(false);
    setQuery('');
    navigate(`/admin/patients/${patientId}`);
  };

  return (
    <div ref={wrapperRef} className="relative w-full max-w-md">
      <div className="relative">
        <Search className="absolute left-3.5 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" />
        <input
          type="text"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          onFocus={() => query.trim().length >= 2 && setIsOpen(true)}
          placeholder="Hasta adı, TCKN, tel veya Randevu ID ile ara..."
          className="w-full pl-10 pr-9 py-2 text-xs rounded-xl border border-slate-200 bg-slate-50/70 focus:bg-white focus:outline-none focus:ring-2 focus:ring-sky-500/20 focus:border-sky-500 transition-all"
        />
        {loading && (
          <Loader2 className="absolute right-3 top-1/2 -translate-y-1/2 w-4 h-4 text-sky-600 animate-spin" />
        )}
      </div>

      {/* Results Dropdown */}
      {isOpen && (
        <div className="absolute top-full left-0 right-0 mt-2 bg-white rounded-2xl shadow-xl border border-slate-100 overflow-hidden z-50 animate-in fade-in slide-in-from-top-1 duration-150">
          {results.length === 0 ? (
            <div className="p-4 text-xs text-slate-400 text-center">Eşleşen hasta veya randevu bulunamadı.</div>
          ) : (
            <div className="max-h-96 overflow-y-auto divide-y divide-slate-100">
              {results.map((item) => (
                <div
                  key={item.patient.id}
                  onClick={() => handleSelectPatient(item.patient.id)}
                  className="p-3 hover:bg-sky-50/50 cursor-pointer transition-colors group flex items-center justify-between"
                >
                  <div className="space-y-1">
                    <div className="flex items-center gap-2">
                      <User className="w-3.5 h-3.5 text-sky-600" />
                      <span className="text-xs font-semibold text-slate-800">
                        {item.patient.first_name} {item.patient.last_name}
                      </span>
                      <span className="text-[10px] text-slate-400">({item.patient.phone})</span>
                    </div>

                    <div className="flex items-center gap-3 text-[11px] text-slate-500">
                      {item.last_appointment ? (
                        <span className="flex items-center gap-1 text-slate-600">
                          <Clock className="w-3 h-3 text-slate-400" />
                          Son: {new Date(item.last_appointment.start_datetime).toLocaleDateString('tr-TR')}
                        </span>
                      ) : (
                        <span className="text-slate-400">Geçmiş randevu yok</span>
                      )}

                      {item.next_appointment && (
                        <span className="flex items-center gap-1 font-medium text-emerald-600">
                          <Calendar className="w-3 h-3 text-emerald-500" />
                          Gelecek: {new Date(item.next_appointment.start_datetime).toLocaleDateString('tr-TR')}
                        </span>
                      )}
                    </div>
                  </div>

                  <ChevronRight className="w-4 h-4 text-slate-300 group-hover:text-sky-600 transition-colors" />
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
};

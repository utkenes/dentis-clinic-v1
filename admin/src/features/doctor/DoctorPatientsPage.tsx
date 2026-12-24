import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { Search, Filter, AlertTriangle, FileText, ChevronRight, Activity } from 'lucide-react';
import { doctorPatientsApi } from '../../lib/api/doctorPatientsApi';
import { DoctorPatientListItem } from '../../types';
import { ClinicalWorkspaceModal } from '../patients/ClinicalWorkspaceModal';

export const DoctorPatientsPage: React.FC = () => {
  const navigate = useNavigate();
  const [patients, setPatients] = useState<DoctorPatientListItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [q, setQ] = useState('');
  const [hasUpcoming, setHasUpcoming] = useState(false);
  const [page, setPage] = useState(1);
  const [selectedClinicalPatient, setSelectedClinicalPatient] = useState<DoctorPatientListItem | null>(null);


  const fetchPatients = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await doctorPatientsApi.getDoctorPatients({
        q: q.trim() || undefined,
        has_upcoming_appointment: hasUpcoming,
        page,
        page_size: 15,
      });
      setPatients(res.items);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Hastalar yüklenirken bir hata oluştu.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchPatients();
  }, [q, hasUpcoming, page]);

  return (
    <div className="p-6 max-w-7xl mx-auto space-y-6">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Hastalarım</h1>
          <p className="text-sm text-gray-500 mt-1">
            Kliniğinizdeki tedavi ve randevu ilişkisi bulunan hastalarınızın listesi.
          </p>
        </div>
      </div>

      {/* Filters & Search */}
      <div className="bg-white p-4 rounded-xl border border-gray-200 shadow-sm flex flex-col md:flex-row gap-4 items-center justify-between">
        <div className="relative flex-1 w-full">
          <Search className="w-5 h-5 absolute left-3.5 top-1/2 -translate-y-1/2 text-gray-400" />
          <input
            type="text"
            placeholder="Hasta adı, soyadı, telefon veya e-posta ile ara..."
            value={q}
            onChange={(e) => {
              setQ(e.target.value);
              setPage(1);
            }}
            className="w-full pl-10 pr-4 py-2 bg-gray-50 border border-gray-200 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-emerald-500 focus:bg-white transition-all"
          />
        </div>

        <button
          onClick={() => {
            setHasUpcoming(!hasUpcoming);
            setPage(1);
          }}
          className={`flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium border transition-colors ${
            hasUpcoming
              ? 'bg-emerald-50 border-emerald-300 text-emerald-700'
              : 'bg-white border-gray-200 text-gray-700 hover:bg-gray-50'
          }`}
        >
          <Filter className="w-4 h-4" />
          <span>Sadece Gelecek Randevusu Olanlar</span>
        </button>
      </div>

      {/* Error / Loading */}
      {error && (
        <div className="p-4 bg-red-50 border border-red-200 rounded-xl text-red-700 text-sm">
          {error}
        </div>
      )}

      {/* Patients Table / List */}
      <div className="bg-white border border-gray-200 rounded-xl shadow-sm overflow-hidden">
        {loading ? (
          <div className="p-12 text-center text-gray-500 text-sm">Hastalar yükleniyor...</div>
        ) : patients.length === 0 ? (
          <div className="p-12 text-center text-gray-500 text-sm">
            Kriterlere uygun hasta kaydı bulunamadı.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm text-gray-600">
              <thead className="bg-gray-50 text-gray-700 font-semibold border-b border-gray-200">
                <tr>
                  <th className="px-6 py-3.5">Hasta Adı Soyadı</th>
                  <th className="px-6 py-3.5">İletişim</th>
                  <th className="px-6 py-3.5">Son Randevu</th>
                  <th className="px-6 py-3.5">Gelecek Randevu</th>
                  <th className="px-6 py-3.5">Medikal Uyarı</th>
                  <th className="px-6 py-3.5">Doküman</th>
                  <th className="px-6 py-3.5 text-right">İşlem</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {patients.map((patient) => (
                  <tr key={patient.id} className="hover:bg-gray-50/80 transition-colors">
                    <td className="px-6 py-4 font-medium text-gray-900 flex items-center gap-3">
                      <div className="w-9 h-9 rounded-full bg-emerald-100 text-emerald-700 font-bold flex items-center justify-center text-sm">
                        {patient.first_name[0]}
                        {patient.last_name[0]}
                      </div>
                      <div>
                        <div className="font-semibold">{patient.first_name} {patient.last_name}</div>
                        {patient.date_of_birth && (
                          <div className="text-xs text-gray-400">Doğum: {patient.date_of_birth}</div>
                        )}
                      </div>
                    </td>

                    <td className="px-6 py-4">
                      <div className="text-gray-900">{patient.phone}</div>
                      {patient.email && <div className="text-xs text-gray-400">{patient.email}</div>}
                    </td>

                    <td className="px-6 py-4 text-xs text-gray-500">
                      {patient.last_appointment ? (
                        new Date(patient.last_appointment).toLocaleDateString('tr-TR', {
                          day: '2-digit',
                          month: 'short',
                          year: 'numeric',
                        })
                      ) : (
                        <span className="text-gray-400">-</span>
                      )}
                    </td>

                    <td className="px-6 py-4 text-xs font-medium text-emerald-700">
                      {patient.next_appointment ? (
                        new Date(patient.next_appointment).toLocaleDateString('tr-TR', {
                          day: '2-digit',
                          month: 'short',
                          year: 'numeric',
                          hour: '2-digit',
                          minute: '2-digit',
                        })
                      ) : (
                        <span className="text-gray-400 font-normal">-</span>
                      )}
                    </td>

                    <td className="px-6 py-4">
                      {patient.has_intake_warning ? (
                        <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-semibold bg-amber-50 text-amber-700 border border-amber-200">
                          <AlertTriangle className="w-3.5 h-3.5 text-amber-600" />
                          <span>Medikal Risk</span>
                        </span>
                      ) : (
                        <span className="text-xs text-gray-400">Normal</span>
                      )}
                    </td>

                    <td className="px-6 py-4 text-xs text-gray-600">
                      <div className="flex items-center gap-1">
                        <FileText className="w-4 h-4 text-gray-400" />
                        <span>{patient.document_count} Belge</span>
                      </div>
                    </td>

                    <td className="px-6 py-4 text-right">
                      <div className="flex items-center justify-end gap-2">
                        <button
                          onClick={() => setSelectedClinicalPatient(patient)}
                          className="inline-flex items-center gap-1 px-3 py-1.5 text-xs font-semibold text-blue-700 bg-blue-50 hover:bg-blue-100 rounded-lg transition-colors"
                        >
                          <Activity className="w-3.5 h-3.5" />
                          <span>Klinik Dosya</span>
                        </button>
                        <button
                          onClick={() => navigate(`/doctor/patients/${patient.id}`)}
                          className="inline-flex items-center gap-1 px-3 py-1.5 text-xs font-semibold text-emerald-700 bg-emerald-50 hover:bg-emerald-100 rounded-lg transition-colors"
                        >
                          <span>Hastayı İncele</span>
                          <ChevronRight className="w-4 h-4" />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Clinical Workspace Modal for Doctor */}
      {selectedClinicalPatient && (
        <ClinicalWorkspaceModal
          patient={{ id: selectedClinicalPatient.id, first_name: selectedClinicalPatient.first_name, last_name: selectedClinicalPatient.last_name } as any}
          isOpen={!!selectedClinicalPatient}
          onClose={() => {
            setSelectedClinicalPatient(null);
            fetchPatients();
          }}
        />
      )}
    </div>
  );
};


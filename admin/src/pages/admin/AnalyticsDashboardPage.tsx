import React, { useEffect, useState } from 'react';
import { ClinicAnalyticsSummary, AnalyticsTimeWindow, DoctorWorkloadMetric } from '../../types/analytics';

export const AnalyticsDashboardPage: React.FC = () => {
  const [summary, setSummary] = useState<ClinicAnalyticsSummary | null>(null);
  const [doctors, setDoctors] = useState<DoctorWorkloadMetric[]>([]);
  const [timeWindow, setTimeWindow] = useState<AnalyticsTimeWindow>(AnalyticsTimeWindow.LAST_30_DAYS);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchAnalytics = async () => {
    try {
      setLoading(true);
      setError(null);
      const token = localStorage.getItem('token');

      const [resSummary, resDoc] = await Promise.all([
        fetch(`/api/v1/admin/analytics/summary?time_window=${timeWindow}`, {
          headers: { Authorization: `Bearer ${token}` },
        }),
        fetch(`/api/v1/admin/analytics/doctors?time_window=${timeWindow}`, {
          headers: { Authorization: `Bearer ${token}` },
        }),
      ]);

      if (!resSummary.ok) {
        const errData = await resSummary.json();
        throw new Error(errData.message || errData.detail || 'Analitik verileri yüklenemedi.');
      }

      const dataSummary = await resSummary.json();
      setSummary(dataSummary);

      if (resDoc.ok) {
        const dataDoc = await resDoc.json();
        setDoctors(dataDoc.doctors || []);
      }
    } catch (err: any) {
      setError(err.message || 'Bir hata oluştu.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchAnalytics();
  }, [timeWindow]);

  const handleExportCSV = async () => {
    const token = localStorage.getItem('token');
    const res = await fetch(`/api/v1/admin/analytics/export?time_window=${timeWindow}`, {
      headers: { Authorization: `Bearer ${token}` },
    });
    if (res.ok) {
      const blob = await res.blob();
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `dentis_analytics_${timeWindow}.csv`;
      a.click();
    } else {
      alert('CSV dışa aktarım başarısız.');
    }
  };

  if (loading) return <div style={{ padding: 24 }}>Analitik verileri yükleniyor...</div>;
  if (error) return <div style={{ padding: 24, color: 'red' }}>Hata: {error}</div>;

  return (
    <div style={{ padding: 24, maxWidth: 1100 }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 20 }}>
        <h1 style={{ fontSize: 24, fontWeight: 'bold' }}>Klinik Analitik & Raporlama</h1>
        <div style={{ display: 'flex', gap: 12 }}>
          <select
            value={timeWindow}
            onChange={(e) => setTimeWindow(e.target.value as AnalyticsTimeWindow)}
            style={{ padding: '8px 12px', borderRadius: 6, border: '1px solid #cbd5e1' }}
          >
            <option value={AnalyticsTimeWindow.TODAY}>Bugün</option>
            <option value={AnalyticsTimeWindow.LAST_7_DAYS}>Son 7 Gün</option>
            <option value={AnalyticsTimeWindow.LAST_30_DAYS}>Son 30 Gün</option>
            <option value={AnalyticsTimeWindow.THIS_MONTH}>Bu Ay</option>
            <option value={AnalyticsTimeWindow.LAST_MONTH}>Geçen Ay</option>
            <option value={AnalyticsTimeWindow.THIS_QUARTER}>Bu Çeyrek</option>
          </select>

          <button
            onClick={handleExportCSV}
            style={{ backgroundColor: '#0284c7', color: '#fff', padding: '8px 16px', borderRadius: 6, border: 'none', fontWeight: 'bold', cursor: 'pointer' }}
          >
            CSV Dışa Aktar
          </button>
        </div>
      </div>

      {/* KPI Cards */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 16, marginBottom: 24 }}>
        <div style={{ padding: 16, border: '1px solid #e2e8f0', borderRadius: 8, backgroundColor: '#f8fafc' }}>
          <div style={{ fontSize: 13, color: '#64748b' }}>Toplam Randevu</div>
          <div style={{ fontSize: 24, fontWeight: 'bold', marginTop: 4 }}>{summary?.total_appointments}</div>
          <div style={{ fontSize: 12, color: '#166534', marginTop: 4 }}>Tamamlanan: {summary?.completed_appointments}</div>
        </div>

        <div style={{ padding: 16, border: '1px solid #e2e8f0', borderRadius: 8, backgroundColor: '#f8fafc' }}>
          <div style={{ fontSize: 13, color: '#64748b' }}>Tamamlanma Oranı</div>
          <div style={{ fontSize: 24, fontWeight: 'bold', marginTop: 4 }}>%{summary?.completion_rate}</div>
          <div style={{ fontSize: 12, color: '#991b1b', marginTop: 4 }}>No-Show: %{summary?.no_show_rate}</div>
        </div>

        <div style={{ padding: 16, border: '1px solid #e2e8f0', borderRadius: 8, backgroundColor: '#f8fafc' }}>
          <div style={{ fontSize: 13, color: '#64748b' }}>Yeni / Aktif Hastalar</div>
          <div style={{ fontSize: 24, fontWeight: 'bold', marginTop: 4 }}>{summary?.new_patients} / {summary?.active_patients}</div>
          <div style={{ fontSize: 12, color: '#64748b', marginTop: 4 }}>Son 90 Gün Aktif</div>
        </div>

        <div style={{ padding: 16, border: '1px solid #e2e8f0', borderRadius: 8, backgroundColor: '#f8fafc' }}>
          <div style={{ fontSize: 13, color: '#64748b' }}>Ortalama Bekleme Süresi</div>
          <div style={{ fontSize: 24, fontWeight: 'bold', marginTop: 4 }}>{summary?.waiting_room.avg_waiting_time_minutes} dk</div>
          <div style={{ fontSize: 12, color: '#64748b', marginTop: 4 }}>Tedavi: {summary?.waiting_room.avg_treatment_duration_minutes} dk</div>
        </div>
      </div>

      {/* Operational Metrics */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 16, marginBottom: 24 }}>
        <div style={{ padding: 16, border: '1px solid #e2e8f0', borderRadius: 8 }}>
          <h3 style={{ fontSize: 15, fontWeight: 'bold', marginBottom: 8 }}>Recall Dönüşümleri</h3>
          <p style={{ margin: 0, fontSize: 14 }}>Günü Gelen / Tamamlanan: <strong>{summary?.recalls_due} / {summary?.recalls_completed}</strong></p>
          <p style={{ margin: '4px 0 0 0', fontSize: 14 }}>Dönüşüm Oranı: <strong>%{summary?.recall_conversion_rate}</strong></p>
        </div>

        <div style={{ padding: 16, border: '1px solid #e2e8f0', borderRadius: 8 }}>
          <h3 style={{ fontSize: 15, fontWeight: 'bold', marginBottom: 8 }}>Diş Laboratuvarı</h3>
          <p style={{ margin: 0, fontSize: 14 }}>Devam Eden İşler: <strong>{summary?.lab_jobs_in_progress}</strong></p>
          <p style={{ margin: '4px 0 0 0', fontSize: 14 }}>Ort. Teslim Süresi: <strong>{summary?.avg_lab_turnaround_days} Gün</strong></p>
        </div>

        <div style={{ padding: 16, border: '1px solid #e2e8f0', borderRadius: 8 }}>
          <h3 style={{ fontSize: 15, fontWeight: 'bold', marginBottom: 8 }}>Envanter & Sterilizasyon</h3>
          <p style={{ margin: 0, fontSize: 14 }}>Kritik / Günü Geçen: <strong>{summary?.low_stock_items_count} / {summary?.expired_lots_count}</strong></p>
          <p style={{ margin: '4px 0 0 0', fontSize: 14 }}>Sterilizasyon Başarısı: <strong>%{summary?.sterilization_success_rate}</strong></p>
        </div>
      </div>

      {/* Doctor Workload Table */}
      <h2 style={{ fontSize: 18, fontWeight: 'bold', marginBottom: 12 }}>Doktor İş Yükü & Performans</h2>
      <table style={{ width: '100%', borderCollapse: 'collapse' }}>
        <thead>
          <tr style={{ backgroundColor: '#f1f5f9', textAlign: 'left' }}>
            <th style={{ padding: 10 }}>Doktor</th>
            <th style={{ padding: 10 }}>Uzmanlık</th>
            <th style={{ padding: 10 }}>Toplam Randevu</th>
            <th style={{ padding: 10 }}>Tamamlanan</th>
            <th style={{ padding: 10 }}>No-Show</th>
            <th style={{ padding: 10 }}>Tekil Hasta</th>
          </tr>
        </thead>
        <tbody>
          {doctors.map((d) => (
            <tr key={d.doctor_id} style={{ borderBottom: '1px solid #e2e8f0' }}>
              <td style={{ padding: 10, fontWeight: 500 }}>{d.doctor_name}</td>
              <td style={{ padding: 10 }}>{d.specialty}</td>
              <td style={{ padding: 10 }}>{d.total_appointments}</td>
              <td style={{ padding: 10 }}>{d.completed_appointments}</td>
              <td style={{ padding: 10 }}>{d.no_show_appointments}</td>
              <td style={{ padding: 10 }}>{d.unique_patients}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
};

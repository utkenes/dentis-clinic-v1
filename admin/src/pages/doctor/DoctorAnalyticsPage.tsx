import React, { useEffect, useState } from 'react';
import { DoctorWorkloadMetric } from '../../types/analytics';

export const DoctorAnalyticsPage: React.FC = () => {
  const [metric, setMetric] = useState<DoctorWorkloadMetric | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const fetchMyAnalytics = async () => {
      try {
        setLoading(true);
        const token = localStorage.getItem('token');
        const res = await fetch('/api/v1/doctor/analytics', {
          headers: { Authorization: `Bearer ${token}` },
        });
        if (!res.ok) throw new Error('Doktor analitiği alınamadı.');
        const data = await res.json();
        setMetric(data);
      } catch (err: any) {
        setError(err.message || 'Hata oluştu.');
      } finally {
        setLoading(false);
      }
    };

    fetchMyAnalytics();
  }, []);

  if (loading) return <div style={{ padding: 24 }}>Doktor verileri yükleniyor...</div>;
  if (error) return <div style={{ padding: 24, color: 'red' }}>Hata: {error}</div>;

  return (
    <div style={{ padding: 24, maxWidth: 800 }}>
      <h1 style={{ fontSize: 24, fontWeight: 'bold', marginBottom: 20 }}>Kişisel Çalışma Özeti</h1>
      <p style={{ color: '#64748b', marginBottom: 24 }}>Hoş geldiniz, {metric?.doctor_name} ({metric?.specialty})</p>

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 16 }}>
        <div style={{ padding: 16, border: '1px solid #e2e8f0', borderRadius: 8, backgroundColor: '#f8fafc' }}>
          <div style={{ fontSize: 13, color: '#64748b' }}>Bakılan Hasta / Randevu</div>
          <div style={{ fontSize: 24, fontWeight: 'bold', marginTop: 4 }}>{metric?.completed_appointments} / {metric?.total_appointments}</div>
        </div>

        <div style={{ padding: 16, border: '1px solid #e2e8f0', borderRadius: 8, backgroundColor: '#f8fafc' }}>
          <div style={{ fontSize: 13, color: '#64748b' }}>Tekil Hasta Sayısı</div>
          <div style={{ fontSize: 24, fontWeight: 'bold', marginTop: 4 }}>{metric?.unique_patients}</div>
        </div>

        <div style={{ padding: 16, border: '1px solid #e2e8f0', borderRadius: 8, backgroundColor: '#f8fafc' }}>
          <div style={{ fontSize: 13, color: '#64748b' }}>Ortalama Tedavi Süresi</div>
          <div style={{ fontSize: 24, fontWeight: 'bold', marginTop: 4 }}>{metric?.avg_treatment_duration_minutes} dk</div>
        </div>
      </div>
    </div>
  );
};

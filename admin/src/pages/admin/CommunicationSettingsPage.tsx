import React, { useEffect, useState } from 'react';
import { CommunicationAutomationRule } from '../../types/communication';

export const CommunicationSettingsPage: React.FC = () => {
  const [rules, setRules] = useState<CommunicationAutomationRule[]>([]);
  const [loading, setLoading] = useState(true);

  const fetchRules = async () => {
    try {
      setLoading(true);
      const token = localStorage.getItem('token');
      const res = await fetch('/api/v1/admin/settings/communications', {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (res.ok) {
        const data = await res.json();
        setRules(data);
      }
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchRules();
  }, []);

  if (loading) return <div style={{ padding: 24 }}>Otomasyon ayarları yükleniyor...</div>;

  return (
    <div style={{ padding: 24, maxWidth: 900 }}>
      <h1 style={{ fontSize: 24, fontWeight: 'bold', marginBottom: 20 }}>Otomatik İletişim Ayarları</h1>

      <div style={{ padding: 16, border: '1px solid #e2e8f0', borderRadius: 8, backgroundColor: '#f8fafc', marginBottom: 20 }}>
        <h3 style={{ fontSize: 16, fontWeight: 'bold', margin: '0 0 8px 0' }}>Otomasyon Kuralları</h3>
        <p style={{ fontSize: 14, color: '#64748b', margin: '0 0 16px 0' }}>
          Randevulardan kaç saat önce bildirim gönderileceğini ve kanal tercihlerini yönetin.
        </p>

        {rules.length === 0 ? (
          <p style={{ fontSize: 14, fontStyle: 'italic' }}>Aktif özel kural bulunmuyor. Varsayılan (24 saat ve 2 saat öncesi) kuralları geçerlidir.</p>
        ) : (
          <ul style={{ paddingLeft: 20 }}>
            {rules.map((r) => (
              <li key={r.id} style={{ marginBottom: 8, fontSize: 14 }}>
                <strong>{r.event_type}</strong> - Kanal: {r.channel} - Zaman: {r.offset_minutes / 60} Saat Önce ({r.is_active ? 'Aktif' : 'Pasif'})
              </li>
            ))}
          </ul>
        )}
      </div>
    </div>
  );
};

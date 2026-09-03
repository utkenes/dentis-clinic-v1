import React, { useEffect, useState } from 'react';
import { ClinicSecuritySummary } from '../../types/security';

export const SecuritySettingsPage: React.FC = () => {
  const [securityData, setSecurityData] = useState<ClinicSecuritySummary | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [actionMessage, setActionMessage] = useState<string | null>(null);

  const fetchSecuritySummary = async () => {
    try {
      setLoading(true);
      const token = localStorage.getItem('token');
      const res = await fetch('/api/v1/admin/settings/security', {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (!res.ok) throw new Error('Güvenlik verileri alınamadı.');
      const data = await res.json();
      setSecurityData(data);
    } catch (err: any) {
      setError(err.message || 'Hata oluştu');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchSecuritySummary();
  }, []);

  const handleUnlockUser = async (userId: number) => {
    try {
      setActionMessage(null);
      const token = localStorage.getItem('token');
      const res = await fetch(`/api/v1/admin/settings/security/unlock-user/${userId}`, {
        method: 'POST',
        headers: { Authorization: `Bearer ${token}` },
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.message || data.detail || 'Kilit açma başarısız');
      setActionMessage(data.message);
      fetchSecuritySummary();
    } catch (err: any) {
      alert(err.message);
    }
  };

  if (loading) return <div style={{ padding: 24 }}>Güvenlik verileri yükleniyor...</div>;
  if (error) return <div style={{ padding: 24, color: 'red' }}>Hata: {error}</div>;

  return (
    <div style={{ padding: 24, maxWidth: 900 }}>
      <h1 style={{ fontSize: 24, fontWeight: 'bold', marginBottom: 16 }}>Klinik Güvenlik Yönetimi</h1>

      {actionMessage && (
        <div style={{ padding: 12, backgroundColor: '#f0fdf4', color: '#166534', borderRadius: 6, marginBottom: 16 }}>
          {actionMessage}
        </div>
      )}

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: 16, marginBottom: 24 }}>
        <div style={{ padding: 16, border: '1px solid #e2e8f0', borderRadius: 8, backgroundColor: '#f8fafc' }}>
          <div style={{ fontSize: 14, color: '#64748b' }}>Klinikteki Toplam Kullanıcı</div>
          <div style={{ fontSize: 28, fontWeight: 'bold', marginTop: 4 }}>{securityData?.total_users || 0}</div>
        </div>

        <div style={{ padding: 16, border: '1px solid #e2e8f0', borderRadius: 8, backgroundColor: securityData?.locked_users_count ? '#fef2f2' : '#f8fafc' }}>
          <div style={{ fontSize: 14, color: '#64748b' }}>Kilitli Hesap Sayısı</div>
          <div style={{ fontSize: 28, fontWeight: 'bold', marginTop: 4, color: securityData?.locked_users_count ? '#dc2626' : '#1e293b' }}>
            {securityData?.locked_users_count || 0}
          </div>
        </div>
      </div>

      <h2 style={{ fontSize: 18, fontWeight: 'bold', marginBottom: 12 }}>Kilitli Hesaplar</h2>
      {securityData?.locked_users.length === 0 ? (
        <p style={{ color: '#64748b', marginBottom: 24 }}>Kilitli kullanıcı hesabı bulunmamaktadır.</p>
      ) : (
        <table style={{ width: '100%', borderCollapse: 'collapse', marginBottom: 24 }}>
          <thead>
            <tr style={{ backgroundColor: '#f1f5f9', textAlign: 'left' }}>
              <th style={{ padding: 8 }}>ID</th>
              <th style={{ padding: 8 }}>E-Posta</th>
              <th style={{ padding: 8 }}>Rol</th>
              <th style={{ padding: 8 }}>Başarısız Giriş</th>
              <th style={{ padding: 8 }}>Kilitlenme Bitiş</th>
              <th style={{ padding: 8 }}>İşlem</th>
            </tr>
          </thead>
          <tbody>
            {securityData?.locked_users.map((u) => (
              <tr key={u.id} style={{ borderBottom: '1px solid #e2e8f0' }}>
                <td style={{ padding: 8 }}>{u.id}</td>
                <td style={{ padding: 8 }}>{u.email}</td>
                <td style={{ padding: 8 }}>{u.role}</td>
                <td style={{ padding: 8 }}>{u.failed_login_count}</td>
                <td style={{ padding: 8 }}>{u.locked_until ? new Date(u.locked_until).toLocaleTimeString() : '-'}</td>
                <td style={{ padding: 8 }}>
                  <button
                    onClick={() => handleUnlockUser(u.id)}
                    style={{ backgroundColor: '#2563eb', color: '#fff', border: 'none', padding: '4px 8px', borderRadius: 4, cursor: 'pointer' }}
                  >
                    Kilidi Aç
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}

      <h2 style={{ fontSize: 18, fontWeight: 'bold', marginBottom: 12 }}>Son Güvenlik Olayları</h2>
      <ul style={{ listStyle: 'none', padding: 0 }}>
        {securityData?.recent_security_events.map((ev) => (
          <li key={ev.id} style={{ padding: '8px 12px', borderBottom: '1px solid #f1f5f9', display: 'flex', justifyContent: 'space-between' }}>
            <span style={{ fontWeight: 500 }}>{ev.action}</span>
            <span style={{ color: '#64748b', fontSize: 13 }}>{new Date(ev.created_at).toLocaleString()}</span>
          </li>
        ))}
      </ul>
    </div>
  );
};

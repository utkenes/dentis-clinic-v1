import React, { useEffect, useState } from 'react';
import { CommunicationMessage, CommunicationMessageStatus, CommunicationChannel } from '../../types/communication';

export const CommunicationCenterPage: React.FC = () => {
  const [messages, setMessages] = useState<CommunicationMessage[]>([]);
  const [channelFilter, setChannelFilter] = useState<string>('');
  const [statusFilter, setStatusFilter] = useState<string>('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchMessages = async () => {
    try {
      setLoading(true);
      setError(null);
      const token = localStorage.getItem('token');
      let url = '/api/v1/admin/communications?limit=50';
      if (channelFilter) url += `&channel=${channelFilter}`;
      if (statusFilter) url += `&status=${statusFilter}`;

      const res = await fetch(url, {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (!res.ok) throw new Error('İletişim mesajları alınamadı.');
      const data = await res.json();
      setMessages(data);
    } catch (err: any) {
      setError(err.message || 'Hata oluştu');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchMessages();
  }, [channelFilter, statusFilter]);

  const handleRetry = async (id: number) => {
    const token = localStorage.getItem('token');
    const res = await fetch(`/api/v1/admin/communications/${id}/retry`, {
      method: 'POST',
      headers: { Authorization: `Bearer ${token}` },
    });
    if (res.ok) {
      fetchMessages();
    } else {
      alert('Yeniden deneme başarısız.');
    }
  };

  const handleCancel = async (id: number) => {
    const token = localStorage.getItem('token');
    const res = await fetch(`/api/v1/admin/communications/${id}/cancel`, {
      method: 'POST',
      headers: { Authorization: `Bearer ${token}` },
    });
    if (res.ok) {
      fetchMessages();
    } else {
      alert('İptal işlemi başarısız.');
    }
  };

  if (loading) return <div style={{ padding: 24 }}>İletişim mesajları yükleniyor...</div>;
  if (error) return <div style={{ padding: 24, color: 'red' }}>Hata: {error}</div>;

  return (
    <div style={{ padding: 24, maxWidth: 1100 }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 20 }}>
        <h1 style={{ fontSize: 24, fontWeight: 'bold' }}>İletişim Merkezi</h1>
        <div style={{ display: 'flex', gap: 12 }}>
          <select
            value={channelFilter}
            onChange={(e) => setChannelFilter(e.target.value)}
            style={{ padding: '8px 12px', borderRadius: 6, border: '1px solid #cbd5e1' }}
          >
            <option value="">Tüm Kanallar</option>
            <option value={CommunicationChannel.EMAIL}>E-Posta</option>
            <option value={CommunicationChannel.SMS}>SMS</option>
            <option value={CommunicationChannel.IN_APP}>Uygulama İçi</option>
          </select>

          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            style={{ padding: '8px 12px', borderRadius: 6, border: '1px solid #cbd5e1' }}
          >
            <option value="">Tüm Durumlar</option>
            <option value={CommunicationMessageStatus.QUEUED}>Sırada</option>
            <option value={CommunicationMessageStatus.PROCESSING}>Gönderiliyor</option>
            <option value={CommunicationMessageStatus.SENT}>Gönderildi</option>
            <option value={CommunicationMessageStatus.FAILED}>Başarısız</option>
            <option value={CommunicationMessageStatus.SKIPPED}>Gönderilmedi (Tercih)</option>
            <option value={CommunicationMessageStatus.CANCELLED}>İptal Edildi</option>
          </select>
        </div>
      </div>

      <table style={{ width: '100%', borderCollapse: 'collapse' }}>
        <thead>
          <tr style={{ backgroundColor: '#f1f5f9', textAlign: 'left' }}>
            <th style={{ padding: 10 }}>ID</th>
            <th style={{ padding: 10 }}>Kanal</th>
            <th style={{ padding: 10 }}>Alıcı</th>
            <th style={{ padding: 10 }}>Konu / Özet</th>
            <th style={{ padding: 10 }}>Durum</th>
            <th style={{ padding: 10 }}>Planlanan Zaman</th>
            <th style={{ padding: 10 }}>İşlem</th>
          </tr>
        </thead>
        <tbody>
          {messages.map((m) => (
            <tr key={m.id} style={{ borderBottom: '1px solid #e2e8f0' }}>
              <td style={{ padding: 10 }}>{m.id}</td>
              <td style={{ padding: 10, fontWeight: 500 }}>{m.channel}</td>
              <td style={{ padding: 10 }}>{m.recipient_masked || '-'}</td>
              <td style={{ padding: 10, maxWidth: 300, whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>
                {m.subject || m.body_snapshot}
              </td>
              <td style={{ padding: 10 }}>
                <span style={{
                  padding: '2px 8px',
                  borderRadius: 4,
                  fontSize: 12,
                  fontWeight: 'bold',
                  backgroundColor: m.status === CommunicationMessageStatus.SENT ? '#dcfce7' : m.status === CommunicationMessageStatus.FAILED ? '#fee2e2' : '#f1f5f9',
                  color: m.status === CommunicationMessageStatus.SENT ? '#166534' : m.status === CommunicationMessageStatus.FAILED ? '#991b1b' : '#334155'
                }}>
                  {m.status}
                </span>
              </td>
              <td style={{ padding: 10, fontSize: 13 }}>{new Date(m.scheduled_for).toLocaleString()}</td>
              <td style={{ padding: 10 }}>
                {m.status === CommunicationMessageStatus.FAILED && (
                  <button
                    onClick={() => handleRetry(m.id)}
                    style={{ backgroundColor: '#2563eb', color: '#fff', border: 'none', padding: '4px 8px', borderRadius: 4, cursor: 'pointer', marginRight: 6 }}
                  >
                    Yeniden Dene
                  </button>
                )}
                {m.status === CommunicationMessageStatus.QUEUED && (
                  <button
                    onClick={() => handleCancel(m.id)}
                    style={{ backgroundColor: '#dc2626', color: '#fff', border: 'none', padding: '4px 8px', borderRadius: 4, cursor: 'pointer' }}
                  >
                    İptal Et
                  </button>
                )}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
};

import React, { useEffect, useState } from 'react';
import { CommunicationTemplate } from '../../types/communication';

export const CommunicationTemplatesPage: React.FC = () => {
  const [templates, setTemplates] = useState<CommunicationTemplate[]>([]);
  const [previewText, setPreviewText] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  const fetchTemplates = async () => {
    try {
      setLoading(true);
      const token = localStorage.getItem('token');
      const res = await fetch('/api/v1/admin/communication-templates', {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (res.ok) {
        const data = await res.json();
        setTemplates(data);
      }
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchTemplates();
  }, []);

  const handlePreview = async (templateId: number) => {
    const token = localStorage.getItem('token');
    const res = await fetch('/api/v1/admin/communication-templates/preview', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${token}` },
      body: JSON.stringify({ template_id: templateId }),
    });
    if (res.ok) {
      const data = await res.json();
      setPreviewText(data.rendered_body);
    } else {
      alert('Şablon önizlemesi oluşturulamadı.');
    }
  };

  if (loading) return <div style={{ padding: 24 }}>Şablonlar yükleniyor...</div>;

  return (
    <div style={{ padding: 24, maxWidth: 1000 }}>
      <h1 style={{ fontSize: 24, fontWeight: 'bold', marginBottom: 20 }}>İletişim Şablon Yönetimi</h1>

      <table style={{ width: '100%', borderCollapse: 'collapse', marginBottom: 24 }}>
        <thead>
          <tr style={{ backgroundColor: '#f1f5f9', textAlign: 'left' }}>
            <th style={{ padding: 10 }}>Kod</th>
            <th style={{ padding: 10 }}>Şablon Adı</th>
            <th style={{ padding: 10 }}>Kanal</th>
            <th style={{ padding: 10 }}>Tür</th>
            <th style={{ padding: 10 }}>İşlem</th>
          </tr>
        </thead>
        <tbody>
          {templates.map((t) => (
            <tr key={t.id} style={{ borderBottom: '1px solid #e2e8f0' }}>
              <td style={{ padding: 10, fontWeight: 500 }}>{t.code}</td>
              <td style={{ padding: 10 }}>{t.name}</td>
              <td style={{ padding: 10 }}>{t.channel}</td>
              <td style={{ padding: 10 }}>{t.is_system ? 'Sistem Varsayılanı' : 'Klinik Özel'}</td>
              <td style={{ padding: 10 }}>
                <button
                  onClick={() => handlePreview(t.id)}
                  style={{ backgroundColor: '#0284c7', color: '#fff', border: 'none', padding: '4px 10px', borderRadius: 4, cursor: 'pointer' }}
                >
                  Önizle
                </button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>

      {previewText && (
        <div style={{ padding: 16, border: '1px solid #0284c7', borderRadius: 8, backgroundColor: '#f0f9ff' }}>
          <h3 style={{ fontSize: 16, fontWeight: 'bold', margin: '0 0 8px 0', color: '#0369a1' }}>Önizleme (Preview)</h3>
          <p style={{ margin: 0, whiteSpace: 'pre-wrap' }}>{previewText}</p>
        </div>
      )}
    </div>
  );
};

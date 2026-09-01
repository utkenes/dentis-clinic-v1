import React, { useState, useEffect } from 'react';
import { Upload, FileText, Download, Trash2, Image, File, AlertCircle, Filter } from 'lucide-react';
import { AttachmentCategory, PatientAttachment } from '../../types';
import api from '../../lib/api/axios';


interface PatientAttachmentsTabProps {
  patientId: number;
}

export const PatientAttachmentsTab: React.FC<PatientAttachmentsTabProps> = ({ patientId }) => {
  const [attachments, setAttachments] = useState<PatientAttachment[]>([]);
  const [selectedCategory, setSelectedCategory] = useState<string>('ALL');
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Upload state
  const [uploadCategory, setUploadCategory] = useState<AttachmentCategory>(AttachmentCategory.OTHER);
  const [uploadNotes, setUploadNotes] = useState('');
  const [selectedFile, setSelectedFile] = useState<File | null>(null);

  const fetchAttachments = async () => {
    try {
      setLoading(true);
      const url = selectedCategory !== 'ALL' 
        ? `/patients/${patientId}/attachments?category=${selectedCategory}`
        : `/patients/${patientId}/attachments`;
      const res = await api.get<PatientAttachment[]>(url);
      setAttachments(res.data);
    } catch (err: any) {
      setError('Dosyalar yüklenirken hata oluştu.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchAttachments();
  }, [patientId, selectedCategory]);

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      setSelectedFile(e.target.files[0]);
    }
  };

  const handleUpload = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedFile) {
      setError('Lütfen bir dosya seçiniz.');
      return;
    }

    setUploading(true);
    setError(null);

    const formData = new FormData();
    formData.append('file', selectedFile);
    formData.append('category', uploadCategory);
    if (uploadNotes) formData.append('notes', uploadNotes);

    try {
      await api.post(`/patients/${patientId}/attachments`, formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });
      setSelectedFile(null);
      setUploadNotes('');
      fetchAttachments();
    } catch (err: any) {
      const msg = err.response?.data?.message || err.response?.data?.detail || 'Dosya yükleme başarısız.';
      setError(msg);
    } finally {
      setUploading(false);
    }
  };

  const handleDelete = async (attId: number) => {
    if (!window.confirm('Bu dosyayı silmek istediğinize emin misiniz?')) return;
    try {
      await api.delete(`/patients/${patientId}/attachments/${attId}`);
      fetchAttachments();
    } catch (err: any) {
      alert('Dosya silinirken bir hata oluştu.');
    }
  };

  const formatFileSize = (bytes: number) => {
    if (bytes < 1024) return bytes + ' B';
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB';
    return (bytes / (1024 * 1024)).toFixed(1) + ' MB';
  };

  return (
    <div className="space-y-6">
      {/* Upload Box */}
      <div className="bg-white p-5 rounded-2xl border border-slate-200/80 shadow-sm">
        <h3 className="text-sm font-semibold text-slate-800 mb-4 flex items-center gap-2">
          <Upload className="w-4 h-4 text-sky-600" />
          <span>Yeni Dosya / Röntgen Yükle</span>
        </h3>

        {error && (
          <div className="mb-4 p-3 rounded-xl bg-red-50 text-red-700 text-sm flex items-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        <form onSubmit={handleUpload} className="grid grid-cols-1 md:grid-cols-4 gap-3 items-end">
          <div>
            <label className="block text-xs font-medium text-slate-600 mb-1">Kategori</label>
            <select
              value={uploadCategory}
              onChange={(e) => setUploadCategory(e.target.value as AttachmentCategory)}
              className="w-full px-3 py-2 text-sm rounded-xl border border-slate-200 bg-slate-50 focus:bg-white"
            >
              <option value={AttachmentCategory.XRAY}>Röntgen (X-Ray)</option>
              <option value={AttachmentCategory.PHOTO}>Klinik Fotoğraf</option>
              <option value={AttachmentCategory.REPORT}>Rapor / Epikriz</option>
              <option value={AttachmentCategory.CONSENT_FORM}>Onam Belgesi</option>
              <option value={AttachmentCategory.LAB_DOCUMENT}>Laboratuvar Belgesi</option>
              <option value={AttachmentCategory.OTHER}>Diğer</option>
            </select>
          </div>

          <div>
            <label className="block text-xs font-medium text-slate-600 mb-1">Dosya Seç (Max 20MB)</label>
            <input
              type="file"
              onChange={handleFileChange}
              accept=".jpg,.jpeg,.png,.pdf,.dcm,.dicom"
              className="w-full text-xs text-slate-500 file:mr-3 file:py-1.5 file:px-3 file:rounded-xl file:border-0 file:text-xs file:font-semibold file:bg-sky-50 file:text-sky-700 hover:file:bg-sky-100"
              required
            />
          </div>

          <div>
            <label className="block text-xs font-medium text-slate-600 mb-1">Not / Açıklama</label>
            <input
              type="text"
              value={uploadNotes}
              onChange={(e) => setUploadNotes(e.target.value)}
              placeholder="Dosya notu..."
              className="w-full px-3 py-2 text-sm rounded-xl border border-slate-200"
            />
          </div>

          <div>
            <button
              type="submit"
              disabled={uploading || !selectedFile}
              className="w-full px-4 py-2 text-sm font-medium text-white bg-sky-600 hover:bg-sky-700 rounded-xl transition-colors disabled:opacity-50"
            >
              {uploading ? 'Yükleniyor...' : 'Yükle'}
            </button>
          </div>
        </form>
      </div>

      {/* Filter and File List */}
      <div className="bg-white rounded-2xl border border-slate-200/80 shadow-sm overflow-hidden">
        <div className="p-4 border-b border-slate-100 flex justify-between items-center bg-slate-50/50">
          <h4 className="text-sm font-semibold text-slate-700 flex items-center gap-2">
            <FileText className="w-4 h-4 text-slate-500" />
            <span>Yüklü Ek Dosyalar ({attachments.length})</span>
          </h4>

          <div className="flex items-center gap-2">
            <Filter className="w-3.5 h-3.5 text-slate-400" />
            <select
              value={selectedCategory}
              onChange={(e) => setSelectedCategory(e.target.value)}
              className="px-2.5 py-1 text-xs rounded-lg border border-slate-200 bg-white"
            >
              <option value="ALL">Tüm Kategoriler</option>
              <option value={AttachmentCategory.XRAY}>Röntgen</option>
              <option value={AttachmentCategory.PHOTO}>Fotoğraf</option>
              <option value={AttachmentCategory.REPORT}>Rapor</option>
              <option value={AttachmentCategory.CONSENT_FORM}>Onam</option>
              <option value={AttachmentCategory.LAB_DOCUMENT}>Laboratuvar</option>
              <option value={AttachmentCategory.OTHER}>Diğer</option>
            </select>
          </div>
        </div>

        {loading ? (
          <div className="p-8 text-center text-sm text-slate-400">Yükleniyor...</div>
        ) : attachments.length === 0 ? (
          <div className="p-8 text-center text-sm text-slate-400">Dosya bulunamadı.</div>
        ) : (
          <div className="divide-y divide-slate-100">
            {attachments.map((att) => (
              <div key={att.id} className="p-4 flex items-center justify-between hover:bg-slate-50/60 transition-colors">
                <div className="flex items-center gap-3">
                  <div className="p-2.5 bg-sky-50 rounded-xl text-sky-600">
                    {att.mime_type.startsWith('image/') ? <Image className="w-5 h-5" /> : <File className="w-5 h-5" />}
                  </div>
                  <div>
                    <div className="text-sm font-medium text-slate-800">{att.original_filename}</div>
                    <div className="text-xs text-slate-400 flex items-center gap-2 mt-0.5">
                      <span className="px-2 py-0.5 rounded-md bg-slate-100 font-semibold text-slate-600">{att.category}</span>
                      <span>{formatFileSize(att.size_bytes)}</span>
                      <span>• {new Date(att.created_at).toLocaleDateString('tr-TR')}</span>
                    </div>
                    {att.notes && <div className="text-xs text-slate-500 mt-1 italic">{att.notes}</div>}
                  </div>
                </div>

                <div className="flex items-center gap-2">
                  <a
                    href={`${api.defaults.baseURL}/patients/${patientId}/attachments/${att.id}/download`}
                    target="_blank"
                    rel="noreferrer"
                    className="p-2 text-slate-600 hover:text-sky-600 hover:bg-sky-50 rounded-lg transition-colors"
                    title="İndir"
                  >
                    <Download className="w-4 h-4" />
                  </a>
                  <button
                    onClick={() => handleDelete(att.id)}
                    className="p-2 text-slate-400 hover:text-red-600 hover:bg-red-50 rounded-lg transition-colors"
                    title="Sil"
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};

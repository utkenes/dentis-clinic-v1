import React, { useEffect, useState } from 'react';
import {
  FileText,
  Download,
  Eye,
  ZoomIn,
  ZoomOut,
  Maximize2,
  X,
  Filter,
  Calendar,
} from 'lucide-react';
import { Card } from '../../components/ui/Card';
import { Badge } from '../../components/ui/Badge';
import { Button } from '../../components/ui/Button';
import { Spinner } from '../../components/ui/Spinner';
import { ClinicalDocument } from '../../types';
import { getPatientDocuments, getDocumentFileUrl } from '../../lib/api/phase13Api';

export const PatientDocumentsPage: React.FC = () => {
  const [documents, setDocuments] = useState<ClinicalDocument[]>([]);
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [selectedType, setSelectedType] = useState<string>('');

  // Image viewer state
  const [activeDoc, setActiveDoc] = useState<ClinicalDocument | null>(null);
  const [zoomLevel, setZoomLevel] = useState<number>(100);

  const fetchDocs = async () => {
    setIsLoading(true);
    setError(null);
    try {
      const data = await getPatientDocuments({
        document_type: selectedType || undefined,
      });
      setDocuments(data);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Belgeler yüklenirken hata oluştu.');
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchDocs();
  }, [selectedType]);

  const isImageMime = (mime: string) => mime.startsWith('image/');

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Sağlık Belgelerim & Röntgenlerim</h1>
          <p className="text-sm text-gray-500">
            Hekiminiz tarafından onaylanan ve görünür kılınan röntgen, tahlil ve klinik belgeleriniz.
          </p>
        </div>
      </div>

      {/* Filter Bar */}
      <Card className="p-4 bg-white shadow-sm flex items-center justify-between gap-4">
        <div className="flex items-center gap-2">
          <Filter className="w-4 h-4 text-gray-500" />
          <select
            className="rounded-lg border border-gray-300 p-2 text-sm"
            value={selectedType}
            onChange={(e) => setSelectedType(e.target.value)}
          >
            <option value="">Tüm Belge Türleri</option>
            <option value="PANORAMIC_XRAY">Panoramik Röntgen</option>
            <option value="PERIAPICAL_XRAY">Periapikal Röntgen</option>
            <option value="INTRAORAL_PHOTO">Ağız İçi Fotoğraf</option>
            <option value="LAB_REPORT">Laboratuvar Raporu</option>
            <option value="MEDICAL_REPORT">Medikal Rapor</option>
            <option value="CONSENT_DOCUMENT">Rıza / Onam Belgesi</option>
            <option value="OTHER">Diğer</option>
          </select>
        </div>
      </Card>

      {/* Document Grid */}
      {isLoading ? (
        <div className="flex justify-center py-12">
          <Spinner size="lg" />
        </div>
      ) : error ? (
        <div className="p-4 bg-red-50 text-red-700 rounded-xl">{error}</div>
      ) : documents.length === 0 ? (
        <Card className="p-12 text-center text-gray-500">
          Kayıtlı görünür sağlık belgesi bulunmamaktadır.
        </Card>
      ) : (
        <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-4">
          {documents.map((doc) => {
            const fileUrl = getDocumentFileUrl(doc.id);
            const isImg = isImageMime(doc.mime_type);

            return (
              <Card key={doc.id} className="p-4 flex flex-col justify-between space-y-3 hover:shadow-md transition-shadow">
                <div className="space-y-2">
                  <div className="h-36 bg-gray-100 rounded-lg overflow-hidden flex items-center justify-center relative border">
                    {isImg ? (
                      <img
                        src={fileUrl}
                        alt={doc.title}
                        className="w-full h-full object-cover cursor-pointer"
                        onClick={() => {
                          setActiveDoc(doc);
                          setZoomLevel(100);
                        }}
                      />
                    ) : (
                      <div className="flex flex-col items-center text-gray-400">
                        <FileText className="w-12 h-12" />
                        <span className="text-xs uppercase font-semibold mt-1">{doc.mime_type.split('/')[1]}</span>
                      </div>
                    )}
                    <div className="absolute top-2 right-2">
                      <Badge variant="info">{doc.document_type}</Badge>
                    </div>
                  </div>

                  <div>
                    <h3 className="font-bold text-sm text-gray-900 truncate">{doc.title}</h3>
                    {doc.description && <p className="text-xs text-gray-500 truncate">{doc.description}</p>}
                    <p className="text-[11px] text-gray-400 flex items-center gap-1 mt-1">
                      <Calendar className="w-3 h-3" />
                      {new Date(doc.document_date).toLocaleDateString('tr-TR')}
                    </p>
                  </div>
                </div>

                <div className="flex gap-2 pt-2 border-t">
                  {isImg && (
                    <Button
                      variant="outline"
                      size="sm"
                      className="flex-1"
                      onClick={() => {
                        setActiveDoc(doc);
                        setZoomLevel(100);
                      }}
                    >
                      <Eye className="w-4 h-4 mr-1" /> İncele
                    </Button>
                  )}
                  <a
                    href={fileUrl}
                    download={doc.file_name}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center justify-center px-3 py-1.5 border border-gray-300 rounded-lg text-xs font-semibold text-gray-700 bg-white hover:bg-gray-50 transition-colors"
                  >
                    <Download className="w-4 h-4 mr-1" /> İndir
                  </a>
                </div>
              </Card>
            );
          })}
        </div>
      )}

      {/* Image Viewer Modal */}
      {activeDoc && (
        <div className="fixed inset-0 z-50 bg-black/80 flex flex-col justify-between p-4">
          <div className="flex items-center justify-between text-white border-b border-gray-800 pb-3">
            <div>
              <h2 className="font-bold text-base">{activeDoc.title}</h2>
              <p className="text-xs text-gray-400">{activeDoc.file_name} ({activeDoc.mime_type})</p>
            </div>
            <div className="flex items-center gap-2">
              <Button
                size="sm"
                variant="outline"
                className="text-white border-gray-700 hover:bg-gray-800"
                onClick={() => setZoomLevel((prev) => Math.min(250, prev + 25))}
              >
                <ZoomIn className="w-4 h-4" />
              </Button>
              <Button
                size="sm"
                variant="outline"
                className="text-white border-gray-700 hover:bg-gray-800"
                onClick={() => setZoomLevel((prev) => Math.max(50, prev - 25))}
              >
                <ZoomOut className="w-4 h-4" />
              </Button>
              <Button
                size="sm"
                variant="outline"
                className="text-white border-gray-700 hover:bg-gray-800"
                onClick={() => setZoomLevel(100)}
              >
                <Maximize2 className="w-4 h-4" />
              </Button>
              <button
                onClick={() => setActiveDoc(null)}
                className="p-2 text-gray-400 hover:text-white rounded-lg transition-colors"
              >
                <X className="w-6 h-6" />
              </button>
            </div>
          </div>

          <div className="flex-1 flex items-center justify-center overflow-auto py-4">
            <img
              src={getDocumentFileUrl(activeDoc.id)}
              alt={activeDoc.title}
              style={{ transform: `scale(${zoomLevel / 100})`, transition: 'transform 0.1s ease' }}
              className="max-h-[80vh] max-w-full object-contain shadow-2xl rounded-lg"
            />
          </div>
        </div>
      )}
    </div>
  );
};

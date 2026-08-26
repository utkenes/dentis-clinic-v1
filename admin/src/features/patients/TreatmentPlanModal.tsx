import React, { useState } from 'react';
import { Modal } from '../../components/ui/Modal';
import { Button } from '../../components/ui/Button';
import { Input } from '../../components/ui/Input';
import { Select } from '../../components/ui/Select';
import { Badge } from '../../components/ui/Badge';
import {
  TreatmentPlan,
  TreatmentPlanItem,
  TreatmentPlanItemStatus,
  TreatmentPlanItemCreate,
  Service,
} from '../../types';
import { Plus, CheckCircle, Clock, XCircle, Play, Trash2, FileCheck } from 'lucide-react';

interface TreatmentPlanModalProps {
  isOpen: boolean;
  onClose: () => void;
  plan: TreatmentPlan | null;
  services: Service[];
  onCreatePlan: (title: string, description?: string) => Promise<void>;
  onAddItem: (planId: number, itemData: TreatmentPlanItemCreate) => Promise<void>;
  onUpdateItemStatus: (planId: number, itemId: number, newStatus: TreatmentPlanItemStatus) => Promise<void>;
  onDeleteItem: (planId: number, itemId: number) => Promise<void>;
  onOpenProcedureModal: (item: TreatmentPlanItem) => void;
  isLoading?: boolean;
}

export const getItemStatusBadge = (status: TreatmentPlanItemStatus) => {
  switch (status) {
    case 'PLANNED':
      return <Badge variant="default"><Clock className="w-3 h-3 mr-1 inline" /> Planlandı</Badge>;
    case 'APPROVED':
      return <Badge variant="info"><CheckCircle className="w-3 h-3 mr-1 inline" /> Onaylandı</Badge>;
    case 'IN_PROGRESS':
      return <Badge variant="warning"><Play className="w-3 h-3 mr-1 inline" /> İşlemde</Badge>;
    case 'COMPLETED':
      return <Badge variant="success"><CheckCircle className="w-3 h-3 mr-1 inline" /> Tamamlandı</Badge>;
    case 'CANCELLED':
      return <Badge variant="danger"><XCircle className="w-3 h-3 mr-1 inline" /> İptal Edildi</Badge>;
    default:
      return <Badge variant="default">{status}</Badge>;
  }
};

export const TreatmentPlanModal: React.FC<TreatmentPlanModalProps> = ({
  isOpen,
  onClose,
  plan,
  services,
  onCreatePlan,
  onAddItem,
  onUpdateItemStatus,
  onDeleteItem,
  onOpenProcedureModal,
  isLoading = false,
}) => {
  // New Plan State
  const [newTitle, setNewTitle] = useState<string>('');
  const [newDescription, setNewDescription] = useState<string>('');

  // New Item State
  const [isAddingItem, setIsAddingItem] = useState<boolean>(false);
  const [toothNumber, setToothNumber] = useState<string>('16');
  const [serviceId, setServiceId] = useState<string>('');
  const [procedureName, setProcedureName] = useState<string>('');
  const [description, setDescription] = useState<string>('');
  const [estimatedCost, setEstimatedCost] = useState<string>('');
  const [error, setError] = useState<string | null>(null);

  const handleCreatePlanSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newTitle.trim()) return;
    setError(null);
    try {
      await onCreatePlan(newTitle.trim(), newDescription.trim() || undefined);
      setNewTitle('');
      setNewDescription('');
    } catch (err: any) {
      setError(err?.response?.data?.detail || err?.message || 'Plan oluşturulamadı.');
    }
  };

  const handleServiceChange = (selectedServiceIdStr: string) => {
    setServiceId(selectedServiceIdStr);
    if (selectedServiceIdStr) {
      const matched = services.find((s) => s.id === Number(selectedServiceIdStr));
      if (matched) {
        setProcedureName(matched.name);
      }
    }
  };

  const handleAddItemSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!plan || !procedureName.trim()) return;
    setError(null);
    try {
      await onAddItem(plan.id, {
        tooth_number: toothNumber ? Number(toothNumber) : null,
        service_id: serviceId ? Number(serviceId) : null,
        procedure_name: procedureName.trim(),
        description: description.trim() || null,
        estimated_cost: estimatedCost ? Number(estimatedCost) : null,
      });
      setIsAddingItem(false);
      setProcedureName('');
      setDescription('');
      setEstimatedCost('');
    } catch (err: any) {
      setError(err?.response?.data?.detail || err?.message || 'Kalem eklenemedi.');
    }
  };

  const handleStatusChange = async (itemId: number, newStatus: TreatmentPlanItemStatus) => {
    if (!plan) return;
    setError(null);
    try {
      await onUpdateItemStatus(plan.id, itemId, newStatus);
    } catch (err: any) {
      setError(err?.response?.data?.detail || err?.message || 'Durum güncellenemedi.');
    }
  };

  const handleDeleteItem = async (itemId: number) => {
    if (!plan) return;
    setError(null);
    try {
      await onDeleteItem(plan.id, itemId);
    } catch (err: any) {
      setError(err?.response?.data?.detail || err?.message || 'Silme işlemi başarısız.');
    }
  };

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title={plan ? `Tedavi Planı Detayı: ${plan.title}` : 'Yeni Tedavi Planı Oluştur'}
      maxWidth="2xl"
    >
      <div className="space-y-6">
        {error && (
          <div className="bg-rose-50 border border-rose-200 text-rose-700 text-xs p-3 rounded-lg flex items-center justify-between">
            <span>{error}</span>
            <button onClick={() => setError(null)} className="text-rose-500 font-bold ml-2">✕</button>
          </div>
        )}

        {!plan ? (
          /* Form for creating new plan */
          <form onSubmit={handleCreatePlanSubmit} className="space-y-4">
            <div>
              <label className="block text-xs font-semibold text-gray-700 mb-1">Plan Başlığı</label>
              <Input
                type="text"
                value={newTitle}
                onChange={(e) => setNewTitle(e.target.value)}
                placeholder="Örn: Kompozit Dolgu ve Diş Taşı Temizliği"
                required
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-gray-700 mb-1">Genel Açıklama</label>
              <textarea
                value={newDescription}
                onChange={(e) => setNewDescription(e.target.value)}
                rows={3}
                className="w-full text-xs rounded-lg border-gray-300 focus:border-sky-500 focus:ring-sky-500 p-2 border"
                placeholder="Tedavi planı ile ilgili ön notlar..."
              />
            </div>
            <div className="flex justify-end gap-2 pt-2 border-t">
              <Button variant="outline" type="button" onClick={onClose}>
                İptal
              </Button>
              <Button variant="primary" type="submit" isLoading={isLoading}>
                Planı Başlat
              </Button>
            </div>
          </form>
        ) : (
          /* View and Manage existing plan items */
          <div className="space-y-6">
            <div className="bg-slate-50 border border-slate-200 p-4 rounded-xl space-y-1">
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold text-gray-500 uppercase tracking-wider">Durum: {plan.status}</span>
                <span className="text-xs text-gray-400">
                  Oluşturulma: {new Date(plan.created_at).toLocaleDateString('tr-TR')}
                </span>
              </div>
              {plan.description && <p className="text-xs text-gray-700 pt-1">{plan.description}</p>}
            </div>

            {/* Plan Items List */}
            <div className="space-y-3">
              <div className="flex items-center justify-between">
                <h4 className="text-sm font-bold text-gray-900">Planlanan Tedavi Adımları ({plan.items.length})</h4>
                {!isAddingItem && (
                  <Button variant="outline" size="sm" onClick={() => setIsAddingItem(true)} className="text-xs">
                    <Plus className="w-3.5 h-3.5 mr-1" /> Yeni İşlem Adımı Ekle
                  </Button>
                )}
              </div>

              {isAddingItem && (
                <form onSubmit={handleAddItemSubmit} className="bg-sky-50/70 border border-sky-200 p-4 rounded-xl space-y-3">
                  <h5 className="text-xs font-bold text-sky-900">Yeni İşlem Adımı Ekle</h5>
                  
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                    <div>
                      <label className="block text-[11px] font-semibold text-gray-700 mb-1">Klinik Hizmet (Seçmeli)</label>
                      <Select
                        value={serviceId}
                        onChange={(e) => handleServiceChange(e.target.value)}
                        options={[
                          { value: '', label: 'Hizmet Seçin (Opsiyonel)' },
                          ...services.map((s) => ({ value: s.id.toString(), label: `${s.name} (${s.duration_minutes} dk)` })),
                        ]}
                      />
                    </div>

                    <div>
                      <label className="block text-[11px] font-semibold text-gray-700 mb-1">Diş Numarası (FDI)</label>
                      <Input
                        type="number"
                        value={toothNumber}
                        onChange={(e) => setToothNumber(e.target.value)}
                        placeholder="Örn: 16 (Boş bırakılabilir)"
                      />
                    </div>
                  </div>

                  <div>
                    <label className="block text-[11px] font-semibold text-gray-700 mb-1">İşlem / Tedavi Adı</label>
                    <Input
                      type="text"
                      value={procedureName}
                      onChange={(e) => setProcedureName(e.target.value)}
                      placeholder="Örn: 16 Numaralı Diş Kompozit Dolgu"
                      required
                    />
                  </div>

                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                    <div>
                      <label className="block text-[11px] font-semibold text-gray-700 mb-1">Tahmini Ücret (TL)</label>
                      <Input
                        type="number"
                        step="0.01"
                        value={estimatedCost}
                        onChange={(e) => setEstimatedCost(e.target.value)}
                        placeholder="Örn: 1500.00"
                      />
                    </div>

                    <div>
                      <label className="block text-[11px] font-semibold text-gray-700 mb-1">Açıklama</label>
                      <Input
                        type="text"
                        value={description}
                        onChange={(e) => setDescription(e.target.value)}
                        placeholder="Örn: Anestezi ile 2 yüzey dolgu"
                      />
                    </div>
                  </div>

                  <div className="flex justify-end gap-2 pt-1">
                    <Button variant="ghost" size="sm" type="button" onClick={() => setIsAddingItem(false)}>
                      İptal
                    </Button>
                    <Button variant="primary" size="sm" type="submit" isLoading={isLoading}>
                      Adımı Kaydet
                    </Button>
                  </div>
                </form>
              )}

              {plan.items.length > 0 ? (
                <div className="space-y-2">
                  {plan.items.map((item, index) => (
                    <div
                      key={item.id}
                      className="bg-white border border-gray-200 rounded-xl p-3.5 flex flex-col sm:flex-row sm:items-center justify-between gap-3 shadow-2xs"
                    >
                      <div className="space-y-1">
                        <div className="flex items-center gap-2">
                          <span className="w-5 h-5 rounded-full bg-gray-100 text-gray-600 text-[11px] font-bold flex items-center justify-center">
                            {index + 1}
                          </span>
                          <h5 className="text-xs font-bold text-gray-900">{item.procedure_name}</h5>
                          {item.tooth_number && (
                            <span className="text-[11px] font-bold text-sky-700 bg-sky-50 border border-sky-200 px-1.5 py-0.5 rounded">
                              Diş #{item.tooth_number}
                            </span>
                          )}
                          {getItemStatusBadge(item.status)}
                        </div>

                        {item.description && <p className="text-xs text-gray-600 pl-7">{item.description}</p>}
                        
                        {item.estimated_cost && (
                          <p className="text-xs font-semibold text-emerald-700 pl-7">
                            Tahmini Tutar: {Number(item.estimated_cost).toLocaleString('tr-TR')} TL
                          </p>
                        )}
                      </div>

                      {/* Action buttons matching state machine */}
                      <div className="flex flex-wrap items-center gap-1.5 pt-2 sm:pt-0 border-t sm:border-t-0 border-gray-100">
                        {item.status === 'PLANNED' && (
                          <>
                            <Button
                              variant="outline"
                              size="sm"
                              onClick={() => handleStatusChange(item.id, 'APPROVED')}
                              className="text-[11px] text-sky-700 hover:bg-sky-50"
                            >
                              Onayla
                            </Button>
                            <Button
                              variant="ghost"
                              size="sm"
                              onClick={() => handleDeleteItem(item.id)}
                              className="text-[11px] text-rose-600 hover:bg-rose-50"
                              title="Planı Sil"
                            >
                              <Trash2 className="w-3.5 h-3.5" />
                            </Button>
                          </>
                        )}

                        {item.status === 'APPROVED' && (
                          <>
                            <Button
                              variant="outline"
                              size="sm"
                              onClick={() => handleStatusChange(item.id, 'IN_PROGRESS')}
                              className="text-[11px] text-amber-700 hover:bg-amber-50"
                            >
                              İşleme Al
                            </Button>
                            <Button
                              variant="ghost"
                              size="sm"
                              onClick={() => handleStatusChange(item.id, 'CANCELLED')}
                              className="text-[11px] text-rose-600 hover:bg-rose-50"
                            >
                              İptal Et
                            </Button>
                          </>
                        )}

                        {item.status === 'IN_PROGRESS' && (
                          <>
                            <Button
                              variant="primary"
                              size="sm"
                              onClick={() => handleStatusChange(item.id, 'COMPLETED')}
                              className="text-[11px] bg-emerald-600 hover:bg-emerald-700"
                            >
                              Tamamlandı İşaretle
                            </Button>
                            <Button
                              variant="ghost"
                              size="sm"
                              onClick={() => handleStatusChange(item.id, 'CANCELLED')}
                              className="text-[11px] text-rose-600 hover:bg-rose-50"
                            >
                              İptal Et
                            </Button>
                          </>
                        )}

                        {/* Button to explicitly record performed procedure */}
                        {item.status !== 'COMPLETED' && item.status !== 'CANCELLED' && (
                          <Button
                            variant="secondary"
                            size="sm"
                            onClick={() => onOpenProcedureModal(item)}
                            className="text-[11px] bg-slate-100 hover:bg-slate-200 text-slate-800"
                            title="Yapılan işlemi tarihçeye işle ve adımı tamamla"
                          >
                            <FileCheck className="w-3.5 h-3.5 mr-1" /> İşlem Kaydet
                          </Button>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              ) : (
                <div className="bg-slate-50 border border-dashed border-gray-300 rounded-xl p-6 text-center text-xs text-gray-500">
                  Bu tedavi planına henüz işlem adımı eklenmemiş. Yukarıdaki &quot;Yeni İşlem Adımı Ekle&quot; butonunu kullanarak adımları belirleyebilirsiniz.
                </div>
              )}
            </div>

            <div className="flex justify-end pt-3 border-t">
              <Button variant="outline" onClick={onClose}>
                Kapat
              </Button>
            </div>
          </div>
        )}
      </div>
    </Modal>
  );
};

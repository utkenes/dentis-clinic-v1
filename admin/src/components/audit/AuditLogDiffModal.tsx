import React from 'react';
import { X, FileText } from 'lucide-react';


interface AuditLogDiffModalProps {
  isOpen: boolean;
  onClose: () => void;
  actionName: string;
  oldValues?: Record<string, any> | null;
  newValues?: Record<string, any> | null;
}

export const AuditLogDiffModal: React.FC<AuditLogDiffModalProps> = ({
  isOpen,
  onClose,
  actionName,
  oldValues,
  newValues,
}) => {
  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/60 backdrop-blur-sm p-4">
      <div className="bg-white rounded-2xl shadow-xl max-w-2xl w-full overflow-hidden border border-slate-100 animate-in fade-in zoom-in duration-200">
        <div className="flex justify-between items-center px-6 py-4 border-b border-slate-100 bg-slate-50/50">
          <div className="flex items-center gap-2 text-slate-800 font-semibold">
            <FileText className="w-5 h-5 text-sky-600" />
            <span>Audit Log Değişiklik Detayı ({actionName})</span>
          </div>
          <button onClick={onClose} className="text-slate-400 hover:text-slate-600 rounded-lg p-1">
            <X className="w-5 h-5" />
          </button>
        </div>

        <div className="p-6 grid grid-cols-2 gap-4">
          <div>
            <h4 className="text-xs font-semibold text-slate-500 uppercase tracking-wider mb-2">Önceki Durum (Before State)</h4>
            <pre className="p-3 bg-slate-900 text-slate-100 rounded-xl text-xs overflow-x-auto max-h-64">
              {oldValues ? JSON.stringify(oldValues, null, 2) : 'Değer Yok'}
            </pre>
          </div>

          <div>
            <h4 className="text-xs font-semibold text-slate-500 uppercase tracking-wider mb-2">Yeni Durum (After State)</h4>
            <pre className="p-3 bg-slate-900 text-emerald-400 rounded-xl text-xs overflow-x-auto max-h-64">
              {newValues ? JSON.stringify(newValues, null, 2) : 'Değer Yok'}
            </pre>
          </div>
        </div>

        <div className="px-6 py-3 border-t border-slate-100 flex justify-end bg-slate-50/30">
          <button onClick={onClose} className="px-4 py-1.5 text-xs font-medium text-slate-700 bg-slate-200 hover:bg-slate-300 rounded-xl transition-colors">
            Kapat
          </button>
        </div>
      </div>
    </div>
  );
};

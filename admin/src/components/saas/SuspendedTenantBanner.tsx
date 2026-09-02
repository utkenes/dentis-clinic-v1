import React from 'react';
import { ShieldAlert, AlertTriangle, CreditCard, Lock } from 'lucide-react';
import { SubscriptionStatus } from '../../types';

interface SuspendedTenantBannerProps {
  status: SubscriptionStatus | string;
  onReactivateClick?: () => void;
}

export const SuspendedTenantBanner: React.FC<SuspendedTenantBannerProps> = ({
  status,
  onReactivateClick,
}) => {
  if (status === SubscriptionStatus.PAST_DUE || status === 'PAST_DUE') {
    return (
      <div className="bg-amber-50 border-b border-amber-200 text-amber-900 px-4 py-2.5 flex items-center justify-between">
        <div className="flex items-center gap-2 text-xs font-medium">
          <AlertTriangle className="w-4 h-4 text-amber-600 shrink-0" />
          <span>
            <strong>Ödeme Uyarısı (PAST DUE):</strong> Son abonelik ödemeniz gerçekleşmedi. Klinik operasyonları devam etmektedir ancak plan yükseltmeleri kısıtlanmıştır.
          </span>
        </div>
        {onReactivateClick && (
          <button
            onClick={onReactivateClick}
            className="px-3 py-1 bg-amber-600 hover:bg-amber-700 text-white font-semibold text-xs rounded-lg shadow-sm flex items-center gap-1 transition-colors shrink-0"
          >
            <CreditCard className="w-3.5 h-3.5" />
            <span>Faturayı Öde</span>
          </button>
        )}
      </div>
    );
  }

  if (status === SubscriptionStatus.SUSPENDED || status === 'SUSPENDED') {
    return (
      <div className="bg-red-600 text-white px-4 py-2.5 flex items-center justify-between shadow-sm">
        <div className="flex items-center gap-2 text-xs font-medium">
          <Lock className="w-4 h-4 text-red-200 shrink-0 animate-pulse" />
          <span>
            <strong>HESAP ASKIYA ALINDI (SUSPENDED):</strong> Fatura ödemesi yapılmadığı için yeni veri ekleme/güncelleme kısıtlanmıştır. Mevcut tıbbi verilerinizi görüntüleyebilir ve aboneliği yenileyebilirsiniz.
          </span>
        </div>
        {onReactivateClick && (
          <button
            onClick={onReactivateClick}
            className="px-3 py-1 bg-white text-red-700 hover:bg-red-50 font-semibold text-xs rounded-lg shadow-sm flex items-center gap-1 transition-colors shrink-0"
          >
            <ShieldAlert className="w-3.5 h-3.5 text-red-600" />
            <span>Yeniden Aktifleştir</span>
          </button>
        )}
      </div>
    );
  }

  if (status === SubscriptionStatus.CANCELLED || status === 'CANCELLED') {
    return (
      <div className="bg-slate-900 text-slate-100 px-4 py-2.5 flex items-center justify-between shadow-sm">
        <div className="flex items-center gap-2 text-xs font-medium">
          <ShieldAlert className="w-4 h-4 text-amber-400 shrink-0" />
          <span>
            <strong>ABONELİK İPTAL EDİLDİ (CANCELLED):</strong> 90 Günlük Yasal Veri Saklama Süresi Aktif. Veri dışa aktarımı yapılabilir.
          </span>
        </div>
      </div>
    );
  }

  return null;
};

import React from 'react';
import { Clock, Sparkles } from 'lucide-react';
import { SubscriptionStatus } from '../../types';

interface TrialStatusBannerProps {
  status: SubscriptionStatus | string;
  daysRemaining?: number;
  onUpgradeClick?: () => void;
}

export const TrialStatusBanner: React.FC<TrialStatusBannerProps> = ({
  status,
  daysRemaining = 14,
  onUpgradeClick,
}) => {
  if (status !== SubscriptionStatus.TRIAL && status !== 'TRIAL') return null;

  return (
    <div className="bg-gradient-to-r from-sky-600 via-indigo-600 to-sky-700 text-white px-4 py-2 flex items-center justify-between shadow-sm">
      <div className="flex items-center gap-2 text-xs font-medium">
        <Clock className="w-4 h-4 text-sky-200 animate-pulse" />
        <span>
          Ücretsiz Deneme Sürümü: Kalan Süre <strong>{daysRemaining} Gün</strong>. Tüm premium özellikleri sınırsız deneyimleyin!
        </span>
      </div>
      {onUpgradeClick && (
        <button
          onClick={onUpgradeClick}
          className="px-3 py-1 bg-white text-sky-700 hover:bg-sky-50 font-semibold text-xs rounded-lg shadow-sm flex items-center gap-1 transition-all"
        >
          <Sparkles className="w-3.5 h-3.5 text-amber-500" />
          <span>Planı Yükselt</span>
        </button>
      )}
    </div>
  );
};

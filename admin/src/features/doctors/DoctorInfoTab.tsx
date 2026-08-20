import React from 'react';
import { Doctor } from '../../types';
import { Badge } from '../../components/ui/Badge';
import { formatDate } from '../../lib/utils/formatters';

export interface DoctorInfoTabProps {
  doctor: Doctor;
}

export const DoctorInfoTab: React.FC<DoctorInfoTabProps> = ({ doctor }) => {
  return (
    <div className="space-y-4 py-2">
      <div className="flex items-center justify-between">
        <h4 className="font-bold text-lg text-gray-900">{`Dr. ${doctor.first_name} ${doctor.last_name}`}</h4>
        <Badge variant={doctor.is_active ? 'success' : 'danger'}>
          {doctor.is_active ? 'Aktif Kadroda' : 'Pasif Durumda'}
        </Badge>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-sm">
        <div className="p-3 bg-gray-50 rounded-xl">
          <p className="text-xs text-gray-500 font-medium">Uzmanlık Alanı</p>
          <p className="font-semibold text-gray-900 mt-0.5">{doctor.specialty || '-'}</p>
        </div>
        <div className="p-3 bg-gray-50 rounded-xl">
          <p className="text-xs text-gray-500 font-medium">Kayıt Tarihi</p>
          <p className="font-semibold text-gray-900 mt-0.5">{formatDate(doctor.created_at)}</p>
        </div>
      </div>

      <div className="p-3 bg-gray-50 rounded-xl">
        <p className="text-xs text-gray-500 font-medium">Biyografi & Özgeçmiş</p>
        <p className="text-sm text-gray-800 mt-1 whitespace-pre-wrap">{doctor.bio || 'Özgeçmiş bilgisi eklenmemiş.'}</p>
      </div>
    </div>
  );
};

import React, { useState } from 'react';
import { Doctor } from '../../types';
import { Modal } from '../../components/ui/Modal';
import { Tabs, Tab } from '../../components/ui/Tabs';
import { DoctorInfoTab } from './DoctorInfoTab';
import { DoctorServicesTab } from './DoctorServicesTab';
import { DoctorScheduleTab } from './DoctorScheduleTab';
import { DoctorTimeOffTab } from './DoctorTimeOffTab';
import { User, Briefcase, Clock, CalendarOff } from 'lucide-react';

export interface DoctorDetailModalProps {
  doctor: Doctor | null;
  isOpen: boolean;
  onClose: () => void;
}

export const DoctorDetailModal: React.FC<DoctorDetailModalProps> = ({ doctor, isOpen, onClose }) => {
  const [activeTab, setActiveTab] = useState<string>('info');

  if (!doctor) return null;

  const tabs: Tab[] = [
    { id: 'info', label: 'Profil Bilgisi', icon: <User className="w-4 h-4" /> },
    { id: 'services', label: 'Sunulan Hizmetler', icon: <Briefcase className="w-4 h-4" /> },
    { id: 'schedules', label: 'Çalışma Saatleri', icon: <Clock className="w-4 h-4" /> },
    { id: 'timeoff', label: 'İzin Dönemleri', icon: <CalendarOff className="w-4 h-4" /> },
  ];

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title={`Doktor Yönetimi: Dr. ${doctor.first_name} ${doctor.last_name}`}
      maxWidth="xl"
    >
      <div className="space-y-4">
        <Tabs tabs={tabs} activeTab={activeTab} onChange={setActiveTab} />

        {activeTab === 'info' && <DoctorInfoTab doctor={doctor} />}
        {activeTab === 'services' && <DoctorServicesTab doctorId={doctor.id} />}
        {activeTab === 'schedules' && <DoctorScheduleTab doctorId={doctor.id} />}
        {activeTab === 'timeoff' && <DoctorTimeOffTab doctorId={doctor.id} />}
      </div>
    </Modal>
  );
};

import React from 'react';
import { NavLink } from 'react-router-dom';
import { Activity, Calendar, Stethoscope, Briefcase, Users, Settings, Shield, Bell } from 'lucide-react';
import { clsx } from 'clsx';
import { useAuth } from '../../lib/auth/AuthContext';
import { UserRole } from '../../types';

export const Sidebar: React.FC = () => {
  const { role } = useAuth();

  const navItems = [
    { label: 'Dashboard', path: '/dashboard', icon: Activity },
    { label: 'Randevular', path: '/appointments', icon: Calendar },
    { label: 'Doktorlar', path: '/doctors', icon: Stethoscope },
    { label: 'Hizmetler', path: '/services', icon: Briefcase },
    { label: 'Hastalar', path: '/patients', icon: Users },
    { label: 'Bildirimler', path: '/notifications', icon: Bell },
    ...(role === UserRole.ADMIN ? [{ label: 'Denetim İzi', path: '/audit-logs', icon: Shield }] : []),
    { label: 'Klinik Ayarları', path: '/clinic', icon: Settings },
  ];

  return (
    <aside className="w-64 bg-white border-r border-gray-200 flex flex-col justify-between h-screen sticky top-0">
      <div className="p-6">
        <div className="flex items-center gap-3 mb-8">
          <div className="p-2.5 bg-sky-600 text-white rounded-xl shadow-sm">
            <Stethoscope className="w-6 h-6" />
          </div>
          <div>
            <h1 className="font-bold text-lg text-gray-900 leading-tight">Dentis Panel</h1>
            <p className="text-xs font-medium text-sky-600">Klinik Yönetimi</p>
          </div>
        </div>

        <nav className="space-y-1.5">
          {navItems.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.path}
                to={item.path}
                className={({ isActive }) =>
                  clsx(
                    'flex items-center gap-3 px-3.5 py-2.5 rounded-lg text-sm font-medium transition-colors',
                    isActive
                      ? 'bg-sky-50 text-sky-700 font-semibold'
                      : 'text-gray-600 hover:bg-gray-50 hover:text-gray-900'
                  )
                }
              >
                <Icon className="w-5 h-5" />
                <span>{item.label}</span>
              </NavLink>
            );
          })}
        </nav>
      </div>

      <div className="p-6 border-t border-gray-100">
        <div className="px-3 py-2 bg-gray-50 rounded-lg text-xs text-gray-500">
          <p className="font-semibold text-gray-700">Yetki Seviyesi:</p>
          <p className="uppercase mt-0.5">{role || 'STAFF'}</p>
        </div>
      </div>
    </aside>
  );
};

import React from 'react';
import { NavLink } from 'react-router-dom';
import { Calendar, Clock, Coffee, User, Stethoscope, Users, Wrench, CalendarClock, CheckSquare, Armchair, LayoutDashboard, Activity } from 'lucide-react';

import { clsx } from 'clsx';
import { useAuth } from '../../lib/auth/AuthContext';

export interface DoctorSidebarProps {
  isMobileOpen?: boolean;
  onCloseMobile?: () => void;
}

export const DoctorSidebar: React.FC<DoctorSidebarProps> = ({ isMobileOpen = false, onCloseMobile }) => {
  const { user } = useAuth();

  const navItems = [
    { label: 'Dashboard', path: '/doctor/dashboard', icon: LayoutDashboard },
    { label: 'Canlı Operasyon Odası', path: '/doctor/chairside-workspace', icon: Activity },
    { label: 'Tedavi Operasyonları', path: '/doctor/treatment', icon: Stethoscope },

    { label: 'Bugünkü Hastalarım', path: '/doctor/today', icon: Armchair },

    { label: 'Takvimim', path: '/doctor/calendar', icon: Calendar },
    { label: 'Randevularım', path: '/doctor/appointments', icon: Clock },
    { label: 'Hastalarım', path: '/doctor/patients', icon: Users },
    { label: 'Lab İşlerim', path: '/doctor/lab-jobs', icon: Wrench },
    { label: 'Kontrollerim', path: '/doctor/recalls', icon: CalendarClock },
    { label: 'Görevlerim', path: '/doctor/tasks', icon: CheckSquare },
    { label: 'İzin Taleplerim', path: '/doctor/time-off', icon: Coffee },
    { label: 'Profilim', path: '/doctor/profile', icon: User },
  ];


  const content = (
    <div className="flex flex-col justify-between h-full p-6">
      <div>
        <div className="flex items-center gap-3 mb-8">
          <div className="p-2.5 bg-emerald-600 text-white rounded-xl shadow-sm">
            <Stethoscope className="w-6 h-6" />
          </div>
          <div>
            <h1 className="font-bold text-lg text-gray-900 leading-tight">Doktor Portalı</h1>
            <p className="text-xs font-medium text-emerald-600">Dentis Clinic</p>
          </div>
        </div>

        <nav className="space-y-1.5">
          {navItems.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.path}
                to={item.path}
                onClick={onCloseMobile}
                className={({ isActive }) =>
                  clsx(
                    'flex items-center gap-3 px-3.5 py-2.5 rounded-lg text-sm font-medium transition-colors',
                    isActive
                      ? 'bg-emerald-50 text-emerald-700 font-semibold'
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

      <div className="pt-6 border-t border-gray-100">
        <div className="px-3 py-2 bg-emerald-50/50 border border-emerald-100 rounded-lg text-xs text-emerald-800">
          <p className="font-semibold text-emerald-900">Aktif Oturum:</p>
          <p className="truncate mt-0.5">{user?.email}</p>
        </div>
      </div>
    </div>
  );

  return (
    <>
      {/* Mobile Backdrop */}
      {isMobileOpen && (
        <div
          className="fixed inset-0 bg-gray-900/50 z-40 md:hidden transition-opacity"
          onClick={onCloseMobile}
          aria-hidden="true"
        />
      )}

      {/* Mobile Drawer */}
      <aside
        className={clsx(
          'fixed inset-y-0 left-0 z-50 w-64 bg-white border-r border-gray-200 transform transition-transform duration-200 ease-in-out md:hidden',
          isMobileOpen ? 'translate-x-0' : '-translate-x-full'
        )}
      >
        {content}
      </aside>

      {/* Desktop Fixed Sidebar */}
      <aside className="hidden md:flex w-64 bg-white border-r border-gray-200 flex-col justify-between h-screen sticky top-0">
        {content}
      </aside>
    </>
  );
};

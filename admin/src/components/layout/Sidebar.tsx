import React from 'react';
import { NavLink } from 'react-router-dom';
import { Activity, Calendar, Stethoscope, Briefcase, Users, Settings, Shield, Bell, FileCheck, UserCheck, Wrench, Building2, BookOpen, CalendarClock, CheckSquare, Armchair, LayoutDashboard, Package, Flame, Layers } from 'lucide-react';
import { clsx } from 'clsx';
import { useAuth } from '../../lib/auth/AuthContext';
import { UserRole } from '../../types';

export interface SidebarProps {
  isMobileOpen?: boolean;
  onCloseMobile?: () => void;
}

export const Sidebar: React.FC<SidebarProps> = ({ isMobileOpen = false, onCloseMobile }) => {
  const { role } = useAuth();

  const navItems = [
    { label: 'Dashboard', path: '/dashboard', icon: LayoutDashboard },
    { label: 'Takvim', path: '/admin/calendar', icon: Calendar },
    { label: 'Canlı Operasyon', path: '/admin/operations', icon: Activity },
    { label: 'Randevular', path: '/appointments', icon: CalendarClock },
    { label: 'Tedavi Odaları', path: '/admin/treatment-rooms', icon: Armchair },
    { label: 'Hastalar', path: '/patients', icon: Users },
    { label: 'Stok & Envanter', path: '/admin/inventory', icon: Package },
    { label: 'Sterilizasyon', path: '/admin/sterilization', icon: Flame },
    { label: 'Alet Setleri', path: '/admin/instrument-sets', icon: Layers },
    { label: 'Doktorlar', path: '/doctors', icon: Stethoscope },
    ...(role === UserRole.ADMIN ? [{ label: 'Personel', path: '/admin/staff', icon: UserCheck }] : []),
    { label: 'Hizmetler', path: '/services', icon: Briefcase },
    { label: 'Lab İşleri', path: '/admin/lab-jobs', icon: Wrench },
    ...(role === UserRole.ADMIN ? [{ label: 'Dental Lablar', path: '/admin/labs', icon: Building2 }] : []),
    ...(role === UserRole.ADMIN ? [{ label: 'Bakım Şablonları', path: '/admin/instruction-templates', icon: BookOpen }] : []),
    { label: 'Hasta Takipleri', path: '/admin/recalls', icon: CalendarClock },
    { label: 'Klinik Görevler', path: '/admin/tasks', icon: CheckSquare },
    { label: 'Bildirimler', path: '/notifications', icon: Bell },
    ...(role === UserRole.ADMIN ? [{ label: 'Onam Şablonları', path: '/admin/consent-templates', icon: FileCheck }] : []),
    ...(role === UserRole.ADMIN ? [{ label: 'Denetim İzi', path: '/audit-logs', icon: Shield }] : []),
    { label: 'Klinik Ayarları', path: '/clinic', icon: Settings },
  ];



  const content = (
    <div className="flex flex-col justify-between h-full p-6">
      <div>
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
                onClick={onCloseMobile}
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

      <div className="pt-6 border-t border-gray-100">
        <div className="px-3 py-2 bg-gray-50 rounded-lg text-xs text-gray-500">
          <p className="font-semibold text-gray-700">Yetki Seviyesi:</p>
          <p className="uppercase mt-0.5">{role || 'STAFF'}</p>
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


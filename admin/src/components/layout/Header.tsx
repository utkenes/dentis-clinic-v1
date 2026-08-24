import React from 'react';
import { LogOut, User as UserIcon, Menu } from 'lucide-react';
import { useAuth } from '../../lib/auth/AuthContext';
import { Badge } from '../ui/Badge';
import { Button } from '../ui/Button';

export interface HeaderProps {
  onToggleMobileMenu?: () => void;
}

export const Header: React.FC<HeaderProps> = ({ onToggleMobileMenu }) => {
  const { user, logout } = useAuth();

  return (
    <header className="h-16 bg-white border-b border-gray-200 px-4 sm:px-8 flex items-center justify-between sticky top-0 z-30">
      <div className="flex items-center gap-3">
        <button
          type="button"
          onClick={onToggleMobileMenu}
          aria-label="Menüyü Aç"
          className="p-2 text-gray-600 hover:text-gray-900 hover:bg-gray-100 rounded-lg md:hidden transition-colors"
        >
          <Menu className="w-5 h-5" />
        </button>
        <h2 className="text-xs sm:text-sm font-medium text-gray-500 truncate">
          Dentis Klinik Yönetim Sistemi
        </h2>
      </div>

      <div className="flex items-center gap-3">
        {user && (
          <div className="flex items-center gap-3">
            <div className="w-8 h-8 rounded-full bg-sky-100 text-sky-700 flex items-center justify-center font-bold text-sm">
              <UserIcon className="w-4 h-4" />
            </div>
            <div className="text-left hidden sm:block">
              <p className="text-sm font-semibold text-gray-900 leading-none">{user.email}</p>
              <div className="mt-1">
                <Badge variant={user.role === 'ADMIN' ? 'success' : 'info'}>{user.role}</Badge>
              </div>
            </div>
          </div>
        )}

        <Button variant="outline" size="sm" onClick={logout} className="ml-1">
          <LogOut className="w-4 h-4 sm:mr-1.5" />
          <span className="hidden sm:inline">Çıkış Yap</span>
        </Button>
      </div>
    </header>
  );
};


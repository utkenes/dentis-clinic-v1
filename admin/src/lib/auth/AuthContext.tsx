import React, { createContext, useContext, useState, useEffect, ReactNode } from 'react';
import { User, UserRole } from '../../types';
import { authApi } from '../api/authApi';

interface AuthContextType {
  user: User | null;
  role: UserRole | null;
  token: string | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  login: (email: string, pass: string) => Promise<void>;
  logout: () => void;
  refetchUser: () => Promise<void>;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export const AuthProvider: React.FC<{ children: ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<User | null>(null);
  const [token, setToken] = useState<string | null>(localStorage.getItem('dentis_admin_token'));
  const [isLoading, setIsLoading] = useState<boolean>(true);

  const fetchCurrentUser = async () => {
    const storedToken = localStorage.getItem('dentis_admin_token');
    if (!storedToken) {
      setUser(null);
      setToken(null);
      setIsLoading(false);
      return;
    }
    try {
      const currentUser = await authApi.getMe();
      if (currentUser.role === UserRole.PATIENT) {
        localStorage.removeItem('dentis_admin_token');
        setUser(null);
        setToken(null);
        throw new Error('Hasta hesaplarının yönetim paneline erişim yetkisi yoktur.');
      }
      setUser(currentUser);
      setToken(storedToken);
    } catch (err) {
      localStorage.removeItem('dentis_admin_token');
      setUser(null);
      setToken(null);
      throw err;
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchCurrentUser().catch(() => {});
  }, []);

  const login = async (email: string, pass: string) => {
    setIsLoading(true);
    try {
      const res = await authApi.login(email, pass);
      localStorage.setItem('dentis_admin_token', res.access_token);
      setToken(res.access_token);

      const currentUser = await authApi.getMe();
      if (currentUser.role === UserRole.PATIENT) {
        localStorage.removeItem('dentis_admin_token');
        setUser(null);
        setToken(null);
        throw new Error('Hasta hesaplarının yönetim paneline erişim yetkisi yoktur.');
      }
      setUser(currentUser);
    } catch (error) {
      localStorage.removeItem('dentis_admin_token');
      setUser(null);
      setToken(null);
      throw error;
    } finally {
      setIsLoading(false);
    }
  };

  const logout = () => {
    localStorage.removeItem('dentis_admin_token');
    setUser(null);
    setToken(null);
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        role: user?.role || null,
        token,
        isAuthenticated: !!user && (user.role === UserRole.ADMIN || user.role === UserRole.STAFF),
        isLoading,
        login,
        logout,
        refetchUser: fetchCurrentUser,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = (): AuthContextType => {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
};

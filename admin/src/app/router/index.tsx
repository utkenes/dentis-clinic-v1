import React from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { useAuth } from '../../lib/auth/AuthContext';
import { MainLayout } from '../../components/layout/MainLayout';
import { LoginPage } from '../../features/auth/LoginPage';
import { RegisterPage } from '../../features/auth/RegisterPage';
import { DashboardPage } from '../../features/dashboard/DashboardPage';
import { AppointmentsPage } from '../../features/appointments/AppointmentsPage';
import { DoctorsPage } from '../../features/doctors/DoctorsPage';
import { ServicesPage } from '../../features/services/ServicesPage';
import { PatientsPage } from '../../features/patients/PatientsPage';
import { NotificationsPage } from '../../features/notifications/NotificationsPage';
import { ClinicSettingsPage } from '../../features/clinic/ClinicSettingsPage';
import { AuditLogsPage } from '../../features/audit/AuditLogsPage';
import { Spinner } from '../../components/ui/Spinner';
import { UserRole } from '../../types';

const ProtectedRoute: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { isAuthenticated, isLoading } = useAuth();

  if (isLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-50">
        <Spinner size="lg" />
      </div>
    );
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" replace />;
  }

  return <>{children}</>;
};

const AdminOnlyRoute: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { role, isLoading } = useAuth();

  if (isLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-50">
        <Spinner size="lg" />
      </div>
    );
  }

  if (role !== UserRole.ADMIN) {
    return <Navigate to="/dashboard" replace />;
  }

  return <>{children}</>;
};

export const AppRouter: React.FC = () => {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/login" element={<LoginPage />} />
        <Route path="/register" element={<RegisterPage />} />

        <Route
          element={
            <ProtectedRoute>
              <MainLayout />
            </ProtectedRoute>
          }
        >
          <Route path="/" element={<Navigate to="/dashboard" replace />} />
          <Route path="/dashboard" element={<DashboardPage />} />
          <Route path="/appointments" element={<AppointmentsPage />} />
          <Route path="/doctors" element={<DoctorsPage />} />
          <Route path="/services" element={<ServicesPage />} />
          <Route path="/patients" element={<PatientsPage />} />
          <Route path="/notifications" element={<NotificationsPage />} />
          <Route
            path="/audit-logs"
            element={
              <AdminOnlyRoute>
                <AuditLogsPage />
              </AdminOnlyRoute>
            }
          />
          <Route path="/clinic" element={<ClinicSettingsPage />} />
        </Route>

        <Route path="*" element={<Navigate to="/dashboard" replace />} />
      </Routes>
    </BrowserRouter>
  );
};

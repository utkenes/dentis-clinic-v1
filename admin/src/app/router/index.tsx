import React from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { useAuth } from '../../lib/auth/AuthContext';
import { MainLayout } from '../../components/layout/MainLayout';
import { PatientLayout } from '../../components/layout/PatientLayout';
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

import { PatientDashboardPage } from '../../features/patient/PatientDashboardPage';
import { PatientBookAppointmentPage } from '../../features/patient/PatientBookAppointmentPage';
import { PatientAppointmentsPage } from '../../features/patient/PatientAppointmentsPage';
import { PatientProfilePage } from '../../features/patient/PatientProfilePage';
import { PatientPreferencesPage } from '../../features/patient/PatientPreferencesPage';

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

const StaffOrAdminRoute: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { role, isLoading } = useAuth();

  if (isLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-50">
        <Spinner size="lg" />
      </div>
    );
  }

  if (role === UserRole.PATIENT) {
    return <Navigate to="/patient" replace />;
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

const PatientOnlyRoute: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { role, isLoading } = useAuth();

  if (isLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-50">
        <Spinner size="lg" />
      </div>
    );
  }

  if (role !== UserRole.PATIENT) {
    return <Navigate to="/dashboard" replace />;
  }

  return <>{children}</>;
};

export const AppRouter: React.FC = () => {
  const { isAuthenticated, role } = useAuth();

  return (
    <BrowserRouter>
      <Routes>
        <Route path="/login" element={<LoginPage />} />
        <Route path="/register" element={<RegisterPage />} />

        {/* Admin & Staff Panel Routes */}
        <Route
          element={
            <ProtectedRoute>
              <StaffOrAdminRoute>
                <MainLayout />
              </StaffOrAdminRoute>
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

        {/* Patient Portal Routes */}
        <Route
          element={
            <ProtectedRoute>
              <PatientOnlyRoute>
                <PatientLayout />
              </PatientOnlyRoute>
            </ProtectedRoute>
          }
        >
          <Route path="/patient" element={<PatientDashboardPage />} />
          <Route path="/patient/book" element={<PatientBookAppointmentPage />} />
          <Route path="/patient/appointments" element={<PatientAppointmentsPage />} />
          <Route path="/patient/profile" element={<PatientProfilePage />} />
          <Route path="/patient/preferences" element={<PatientPreferencesPage />} />
        </Route>

        {/* Fallback Route */}
        <Route
          path="*"
          element={
            isAuthenticated && role === UserRole.PATIENT ? (
              <Navigate to="/patient" replace />
            ) : (
              <Navigate to="/dashboard" replace />
            )
          }
        />
      </Routes>
    </BrowserRouter>
  );
};

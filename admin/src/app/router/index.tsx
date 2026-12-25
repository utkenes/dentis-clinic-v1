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
import { PatientIntakeFormPage } from '../../features/patient/PatientIntakeFormPage';
import { PatientDocumentsPage } from '../../features/patient/PatientDocumentsPage';
import { PatientConsentsPage } from '../../features/patient/PatientConsentsPage';

import { DoctorLayout } from '../../components/layout/DoctorLayout';
import { DoctorDashboardPage } from '../../features/doctor/DoctorDashboardPage';
import { DoctorAppointmentsPage } from '../../features/doctor/DoctorAppointmentsPage';
import { DoctorAppointmentDetailPage } from '../../features/doctor/DoctorAppointmentDetailPage';
import { DoctorSchedulePage } from '../../features/doctor/DoctorSchedulePage';
import { DoctorTimeOffPage } from '../../features/doctor/DoctorTimeOffPage';
import { DoctorProfilePage } from '../../features/doctor/DoctorProfilePage';
import { DoctorPatientsPage } from '../../features/doctor/DoctorPatientsPage';
import { DoctorPatientDetailPage } from '../../features/doctor/DoctorPatientDetailPage';

import { AdminConsentTemplatesPage } from '../../features/admin/AdminConsentTemplatesPage';
import { AdminStaffPage } from '../../features/admin/AdminStaffPage';

import { AdminLabsPage } from '../../pages/admin/AdminLabsPage';
import { AdminLabJobsPage } from '../../pages/admin/AdminLabJobsPage';
import { AdminInstructionTemplatesPage } from '../../pages/admin/AdminInstructionTemplatesPage';
import { AdminRecallsPage } from '../../pages/admin/AdminRecallsPage';
import { AdminTasksPage } from '../../pages/admin/AdminTasksPage';
import { AdminOperationsPage } from '../../pages/admin/AdminOperationsPage';
import { AdminTreatmentRoomsPage } from '../../pages/admin/AdminTreatmentRoomsPage';
import { AdminInventoryDashboardPage } from '../../pages/admin/AdminInventoryDashboardPage';
import { AdminInventoryItemDetailPage } from '../../pages/admin/AdminInventoryItemDetailPage';
import { AdminSterilizationDashboardPage } from '../../pages/admin/AdminSterilizationDashboardPage';
import { AdminInstrumentSetsPage } from '../../pages/admin/AdminInstrumentSetsPage';
import { AdminCalendarPage } from '../../pages/admin/AdminCalendarPage';
import { DoctorCalendarPage } from '../../pages/doctor/DoctorCalendarPage';


import { DoctorLabJobsPage } from '../../pages/doctor/DoctorLabJobsPage';

import { DoctorRecallsPage } from '../../pages/doctor/DoctorRecallsPage';
import { DoctorTasksPage } from '../../pages/doctor/DoctorTasksPage';
import { DoctorTodayPage } from '../../pages/doctor/DoctorTodayPage';
import { DoctorTreatmentPage } from '../../pages/doctor/DoctorTreatmentPage';
import { DoctorChairsideWorkspacePage } from '../../pages/doctor/DoctorChairsideWorkspacePage';



import { PatientPrescriptionsPage } from '../../pages/patient/PatientPrescriptionsPage';
import { PatientInstructionsPage } from '../../pages/patient/PatientInstructionsPage';
import { PatientAiAssistantPage } from '../../pages/patient/PatientAiAssistantPage';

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

  if (role === UserRole.DOCTOR) {
    return <Navigate to="/doctor/dashboard" replace />;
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
    return <Navigate to={role === UserRole.DOCTOR ? '/doctor/dashboard' : '/dashboard'} replace />;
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
    return <Navigate to={role === UserRole.DOCTOR ? '/doctor/dashboard' : '/dashboard'} replace />;
  }

  return <>{children}</>;
};

const DoctorOnlyRoute: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { role, isLoading } = useAuth();

  if (isLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-50">
        <Spinner size="lg" />
      </div>
    );
  }

  if (role !== UserRole.DOCTOR) {
    return <Navigate to={role === UserRole.PATIENT ? '/patient' : '/dashboard'} replace />;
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
          <Route
            path="/admin/consent-templates"
            element={
              <AdminOnlyRoute>
                <AdminConsentTemplatesPage />
              </AdminOnlyRoute>
            }
          />
          <Route
            path="/admin/staff"
            element={
              <AdminOnlyRoute>
                <AdminStaffPage />
              </AdminOnlyRoute>
            }
          />
          <Route path="/admin/calendar" element={<AdminCalendarPage />} />
          <Route path="/admin/labs" element={<AdminLabsPage />} />
          <Route path="/admin/lab-jobs" element={<AdminLabJobsPage />} />
          <Route path="/admin/instruction-templates" element={<AdminInstructionTemplatesPage />} />
          <Route path="/admin/recalls" element={<AdminRecallsPage />} />
          <Route path="/admin/tasks" element={<AdminTasksPage />} />
          <Route path="/admin/operations" element={<AdminOperationsPage />} />
          <Route path="/admin/treatment-rooms" element={<AdminTreatmentRoomsPage />} />
          <Route path="/admin/inventory" element={<AdminInventoryDashboardPage />} />
          <Route path="/admin/inventory/items/:id" element={<AdminInventoryItemDetailPage />} />
          <Route path="/admin/sterilization" element={<AdminSterilizationDashboardPage />} />
          <Route path="/admin/instrument-sets" element={<AdminInstrumentSetsPage />} />
          <Route path="/clinic" element={<ClinicSettingsPage />} />

        </Route>

        {/* Doctor Portal Routes */}
        <Route
          element={
            <ProtectedRoute>
              <DoctorOnlyRoute>
                <DoctorLayout />
              </DoctorOnlyRoute>
            </ProtectedRoute>
          }
        >
          <Route path="/doctor" element={<Navigate to="/doctor/dashboard" replace />} />
          <Route path="/doctor/dashboard" element={<DoctorDashboardPage />} />
          <Route path="/doctor/chairside-workspace" element={<DoctorChairsideWorkspacePage />} />
          <Route path="/doctor/treatment" element={<DoctorTreatmentPage />} />

          <Route path="/doctor/today" element={<DoctorTodayPage />} />

          <Route path="/doctor/calendar" element={<DoctorCalendarPage />} />
          <Route path="/doctor/appointments" element={<DoctorAppointmentsPage />} />

          <Route path="/doctor/appointments/:id" element={<DoctorAppointmentDetailPage />} />
          <Route path="/doctor/patients" element={<DoctorPatientsPage />} />
          <Route path="/doctor/patients/:patientId" element={<DoctorPatientDetailPage />} />
          <Route path="/doctor/lab-jobs" element={<DoctorLabJobsPage />} />
          <Route path="/doctor/recalls" element={<DoctorRecallsPage />} />
          <Route path="/doctor/tasks" element={<DoctorTasksPage />} />
          <Route path="/doctor/schedule" element={<DoctorSchedulePage />} />
          <Route path="/doctor/time-off" element={<DoctorTimeOffPage />} />
          <Route path="/doctor/profile" element={<DoctorProfilePage />} />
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
          <Route path="/patient/ai-assistant" element={<PatientAiAssistantPage />} />
          <Route path="/patient/book" element={<PatientBookAppointmentPage />} />
          <Route path="/patient/appointments" element={<PatientAppointmentsPage />} />
          <Route path="/patient/appointments/:appointmentId/intake" element={<PatientIntakeFormPage />} />
          <Route path="/patient/prescriptions" element={<PatientPrescriptionsPage />} />
          <Route path="/patient/instructions" element={<PatientInstructionsPage />} />
          <Route path="/patient/documents" element={<PatientDocumentsPage />} />
          <Route path="/patient/consents" element={<PatientConsentsPage />} />
          <Route path="/patient/profile" element={<PatientProfilePage />} />
          <Route path="/patient/preferences" element={<PatientPreferencesPage />} />
        </Route>

        {/* Fallback Route */}
        <Route
          path="*"
          element={
            isAuthenticated ? (
              role === UserRole.DOCTOR ? (
                <Navigate to="/doctor/dashboard" replace />
              ) : role === UserRole.PATIENT ? (
                <Navigate to="/patient" replace />
              ) : (
                <Navigate to="/dashboard" replace />
              )
            ) : (
              <Navigate to="/login" replace />
            )
          }
        />
      </Routes>
    </BrowserRouter>
  );
};

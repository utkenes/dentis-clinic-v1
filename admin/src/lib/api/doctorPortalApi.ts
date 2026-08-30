import { apiClient } from './axios';
import {
  DoctorDashboard,
  Appointment,
  DoctorTimeOffRequest,
  DoctorProfile,
  PatientQuickView,
} from '../../types';

export const getDoctorDashboard = async (): Promise<DoctorDashboard> => {
  const response = await apiClient.get<DoctorDashboard>('/doctor/dashboard');
  return response.data;
};

export const getDoctorServices = async (): Promise<any[]> => {
  const response = await apiClient.get<any[]>('/doctor/services');
  return response.data;
};

export const getDoctorAppointments = async (params?: {
  date?: string;
  date_from?: string;
  date_to?: string;
  status?: string;
}): Promise<Appointment[]> => {
  const response = await apiClient.get<Appointment[]>('/doctor/appointments', { params });
  return response.data;
};

export const getDoctorAppointmentDetail = async (id: number): Promise<Appointment> => {
  const response = await apiClient.get<Appointment>(`/doctor/appointments/${id}`);
  return response.data;
};

export const updateDoctorAppointmentStatus = async (
  id: number,
  data: { status: string; reason?: string }
): Promise<Appointment> => {
  const response = await apiClient.patch<Appointment>(`/doctor/appointments/${id}/status`, data);
  return response.data;
};

export const rescheduleDoctorAppointment = async (
  id: number,
  data: { date: string; start_time: string; reason?: string }
): Promise<Appointment> => {
  const response = await apiClient.patch<Appointment>(`/doctor/appointments/${id}/reschedule`, data);
  return response.data;
};

export const getDoctorAvailability = async (params: {
  service_id: number;
  date: string;
  exclude_appointment_id?: number;
}): Promise<{ date: string; slots: { start_datetime: string; end_datetime: string }[] }> => {
  const response = await apiClient.get('/doctor/availability', { params });
  return response.data;
};

export const createTimeOffRequest = async (data: {
  start_at: string;
  end_at: string;
  reason?: string;
}): Promise<DoctorTimeOffRequest> => {
  const response = await apiClient.post<DoctorTimeOffRequest>('/doctor/time-off-requests', data);
  return response.data;
};

export const getDoctorTimeOffRequests = async (status?: string): Promise<DoctorTimeOffRequest[]> => {
  const response = await apiClient.get<DoctorTimeOffRequest[]>('/doctor/time-off-requests', {
    params: { status },
  });
  return response.data;
};

export const cancelTimeOffRequest = async (id: number): Promise<DoctorTimeOffRequest> => {
  const response = await apiClient.patch<DoctorTimeOffRequest>(`/doctor/time-off-requests/${id}/cancel`);
  return response.data;
};

export const getDoctorSchedule = async (params?: {
  date_from?: string;
  date_to?: string;
}): Promise<{ working_periods: any[]; appointments: Appointment[]; approved_time_offs: DoctorTimeOffRequest[] }> => {
  const response = await apiClient.get('/doctor/schedule', { params });
  return response.data;
};

export const getPatientQuickView = async (patientId: number): Promise<PatientQuickView> => {
  const response = await apiClient.get<PatientQuickView>(`/doctor/patients/${patientId}`);
  return response.data;
};

export const addDoctorClinicalNote = async (
  patientId: number,
  data: { note_type?: string; content: string }
): Promise<any> => {
  const response = await apiClient.post(`/doctor/patients/${patientId}/notes`, data);
  return response.data;
};

export const recordDoctorProcedure = async (
  patientId: number,
  data: { procedure_name: string; appointment_id?: number; notes?: string; performed_at: string }
): Promise<any> => {
  const response = await apiClient.post(`/doctor/patients/${patientId}/procedures`, data);
  return response.data;
};

export const getDoctorProfile = async (): Promise<DoctorProfile> => {
  const response = await apiClient.get<DoctorProfile>('/doctor/profile');
  return response.data;
};

export const updateDoctorProfile = async (data: {
  bio?: string;
  image_url?: string;
}): Promise<DoctorProfile> => {
  const response = await apiClient.patch<DoctorProfile>('/doctor/profile', data);
  return response.data;
};

export const getAdminTimeOffRequests = async (status?: string): Promise<DoctorTimeOffRequest[]> => {
  const response = await apiClient.get<DoctorTimeOffRequest[]>('/admin/doctors/time-off-requests/all', {
    params: { status },
  });
  return response.data;
};

export const reviewAdminTimeOffRequest = async (
  id: number,
  data: { status: string; rejection_reason?: string }
): Promise<DoctorTimeOffRequest> => {
  const response = await apiClient.patch<DoctorTimeOffRequest>(
    `/admin/doctors/time-off-requests/${id}/review`,
    data
  );
  return response.data;
};

import { apiClient } from './axios';
import { Appointment, AppointmentStatus } from '../../types';

export interface AppointmentFilterParams {
  date?: string;
  doctor_id?: number;
  status?: AppointmentStatus;
}

export const appointmentsApi = {
  getAppointments: async (params?: AppointmentFilterParams): Promise<Appointment[]> => {
    const response = await apiClient.get<Appointment[]>('/admin/appointments', { params });
    return response.data;
  },
  getAppointmentById: async (id: number): Promise<Appointment> => {
    const response = await apiClient.get<Appointment>(`/appointments/${id}`);
    return response.data;
  },
  updateStatus: async (id: number, status: AppointmentStatus): Promise<Appointment> => {
    const response = await apiClient.patch<Appointment>(`/admin/appointments/${id}/status`, { status });
    return response.data;
  },
};

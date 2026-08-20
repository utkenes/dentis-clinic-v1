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
};

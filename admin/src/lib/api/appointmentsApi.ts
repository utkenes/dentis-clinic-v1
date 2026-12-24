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
  getMyAppointments: async (): Promise<Appointment[]> => {
    const response = await apiClient.get<Appointment[]>('/appointments/me');
    return response.data;
  },
  getAppointmentById: async (id: number): Promise<Appointment> => {
    const response = await apiClient.get<Appointment>(`/appointments/${id}`);
    return response.data;
  },
  createAppointment: async (data: { doctor_id: number; service_id: number; start_datetime: string; notes?: string }): Promise<Appointment> => {
    const response = await apiClient.post<Appointment>('/appointments', data);
    return response.data;
  },
  cancelAppointment: async (id: number): Promise<Appointment> => {
    const response = await apiClient.post<Appointment>(`/appointments/${id}/cancel`);
    return response.data;
  },
  getAvailability: async (clinicId: number, doctorId: number, serviceId: number, dateStr: string): Promise<{ available_slots: string[] }> => {
    const response = await apiClient.get<{ available_slots: string[] }>(`/clinics/${clinicId}/availability`, {
      params: { doctor_id: doctorId, service_id: serviceId, date: dateStr },
    });
    return response.data;
  },

  updateStatus: async (id: number, status: AppointmentStatus): Promise<Appointment> => {
    const response = await apiClient.patch<Appointment>(`/admin/appointments/${id}/status`, { status });
    return response.data;
  },

  getCalendarEvents: async (params: {
    start: string;
    end: string;
    doctor_id?: number;
    service_id?: number;
    room_id?: number;
    status?: AppointmentStatus;
  }) => {
    const response = await apiClient.get('/admin/appointments/calendar', { params });
    return response.data;
  },

  getDoctorCalendarEvents: async (params: {
    start: string;
    end: string;
    service_id?: number;
    room_id?: number;
  }) => {
    const response = await apiClient.get('/doctor/calendar', { params });
    return response.data;
  },
};


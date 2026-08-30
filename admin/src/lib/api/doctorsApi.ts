import { apiClient } from './axios';
import { Doctor, DoctorCreateInput, DoctorUpdateInput, DoctorTimeOffRequest, Service } from '../../types';

export const doctorsApi = {
  getDoctors: async (): Promise<Doctor[]> => {
    const response = await apiClient.get<Doctor[]>('/admin/doctors');
    return response.data;
  },
  getPublicDoctors: async (clinicId: number): Promise<Doctor[]> => {
    const response = await apiClient.get<Doctor[]>(`/clinics/${clinicId}/doctors`);
    return response.data;
  },

  getDoctorById: async (id: number): Promise<Doctor> => {
    const response = await apiClient.get<Doctor>(`/admin/doctors/${id}`);
    return response.data;
  },
  createDoctor: async (data: DoctorCreateInput): Promise<Doctor> => {
    const response = await apiClient.post<Doctor>('/admin/doctors', data);
    return response.data;
  },
  updateDoctor: async (id: number, data: DoctorUpdateInput): Promise<Doctor> => {
    const response = await apiClient.patch<Doctor>(`/admin/doctors/${id}`, data);
    return response.data;
  },
  deactivateDoctor: async (id: number): Promise<Doctor> => {
    const response = await apiClient.delete<Doctor>(`/admin/doctors/${id}`);
    return response.data;
  },
  getDoctorServices: async (doctorId: number): Promise<Service[]> => {
    const response = await apiClient.get<Service[]>(`/admin/doctors/${doctorId}/services`);
    return response.data;
  },
  updateDoctorServices: async (doctorId: number, serviceIds: number[]): Promise<Doctor> => {
    const response = await apiClient.put<Doctor>(`/admin/doctors/${doctorId}/services`, serviceIds);
    return response.data;
  },
  getDoctorTimeOffRequests: async (doctorId: number): Promise<DoctorTimeOffRequest[]> => {
    const response = await apiClient.get<DoctorTimeOffRequest[]>(`/admin/doctors/${doctorId}/time-off-requests`);
    return response.data;
  },
  getAllTimeOffRequests: async (status?: string): Promise<DoctorTimeOffRequest[]> => {
    const response = await apiClient.get<DoctorTimeOffRequest[]>('/admin/doctors/time-off-requests/all', {
      params: { status },
    });
    return response.data;
  },
  reviewTimeOffRequest: async (id: number, data: { status: string; rejection_reason?: string }): Promise<DoctorTimeOffRequest> => {
    const response = await apiClient.patch<DoctorTimeOffRequest>(`/admin/doctors/time-off-requests/${id}/review`, data);
    return response.data;
  },
};

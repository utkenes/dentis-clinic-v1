import { apiClient } from './axios';
import { Doctor, DoctorCreateInput, DoctorUpdateInput, Service } from '../../types';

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
};

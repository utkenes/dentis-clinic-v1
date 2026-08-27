import { apiClient } from './axios';
import { Service, ServiceCreateInput, ServiceUpdateInput } from '../../types';

export const servicesApi = {
  getServices: async (): Promise<Service[]> => {
    const response = await apiClient.get<Service[]>('/admin/services');
    return response.data;
  },
  getPublicServices: async (clinicId: number): Promise<Service[]> => {
    const response = await apiClient.get<Service[]>(`/clinics/${clinicId}/services`);
    return response.data;
  },

  getServiceById: async (id: number): Promise<Service> => {
    const response = await apiClient.get<Service>(`/admin/services/${id}`);
    return response.data;
  },
  createService: async (data: ServiceCreateInput): Promise<Service> => {
    const response = await apiClient.post<Service>('/admin/services', data);
    return response.data;
  },
  updateService: async (id: number, data: ServiceUpdateInput): Promise<Service> => {
    const response = await apiClient.patch<Service>(`/admin/services/${id}`, data);
    return response.data;
  },
  deactivateService: async (id: number): Promise<Service> => {
    const response = await apiClient.delete<Service>(`/admin/services/${id}`);
    return response.data;
  },
};

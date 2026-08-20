import { apiClient } from './axios';
import { Clinic, ClinicUpdateInput } from '../../types';

export const clinicApi = {
  getClinic: async (): Promise<Clinic> => {
    const response = await apiClient.get<Clinic>('/admin/clinic');
    return response.data;
  },
  updateClinic: async (data: ClinicUpdateInput): Promise<Clinic> => {
    const response = await apiClient.patch<Clinic>('/admin/clinic', data);
    return response.data;
  },
};

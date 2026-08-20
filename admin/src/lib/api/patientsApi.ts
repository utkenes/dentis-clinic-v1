import { apiClient } from './axios';
import { Patient } from '../../types';

export const patientsApi = {
  getPatients: async (): Promise<Patient[]> => {
    const response = await apiClient.get<Patient[]>('/admin/patients');
    return response.data;
  },
};

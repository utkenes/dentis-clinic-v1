import { apiClient } from './axios';
import { DashboardSummary } from '../../types';

export const dashboardApi = {
  getSummary: async (): Promise<DashboardSummary> => {
    const response = await apiClient.get<DashboardSummary>('/admin/dashboard');
    return response.data;
  },
};

import { apiClient as api } from './axios';
import {
  ClinicalTaskCreateInput,
  ClinicalTaskStatusUpdateInput,
  ClinicalTaskResponse,
  TaskStatus,
} from '../../types';

export const tasksApi = {
  // Admin Tasks
  getAdminTasks: async (params?: {
    patient_id?: number;
    doctor_id?: number;
    assigned_user_id?: number;
    status_filter?: TaskStatus;
    overdue_only?: boolean;
    high_priority_only?: boolean;
  }): Promise<ClinicalTaskResponse[]> => {
    const res = await api.get<ClinicalTaskResponse[]>('/admin/tasks', { params });
    return res.data;
  },

  createAdminTask: async (data: ClinicalTaskCreateInput): Promise<ClinicalTaskResponse> => {
    const res = await api.post<ClinicalTaskResponse>('/admin/tasks', data);
    return res.data;
  },

  updateAdminTaskStatus: async (taskId: number, data: ClinicalTaskStatusUpdateInput): Promise<ClinicalTaskResponse> => {
    const res = await api.patch<ClinicalTaskResponse>(`/admin/tasks/${taskId}/status`, data);
    return res.data;
  },

  // Doctor Tasks
  getDoctorTasks: async (params?: {
    assigned_to_me?: boolean;
    patient_id?: number;
    status_filter?: TaskStatus;
    overdue_only?: boolean;
    high_priority_only?: boolean;
  }): Promise<ClinicalTaskResponse[]> => {
    const res = await api.get<ClinicalTaskResponse[]>('/doctor/tasks', { params });
    return res.data;
  },

  createDoctorTask: async (data: ClinicalTaskCreateInput): Promise<ClinicalTaskResponse> => {
    const res = await api.post<ClinicalTaskResponse>('/doctor/tasks', data);
    return res.data;
  },

  updateDoctorTaskStatus: async (taskId: number, data: ClinicalTaskStatusUpdateInput): Promise<ClinicalTaskResponse> => {
    const res = await api.patch<ClinicalTaskResponse>(`/doctor/tasks/${taskId}/status`, data);
    return res.data;
  },
};

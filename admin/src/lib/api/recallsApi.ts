import { apiClient as api } from './axios';
import {
  RecallCreateInput,
  RecallStatusUpdateInput,
  RecallResponse,
  RecallStatus,
} from '../../types';

export const recallsApi = {
  // Admin Recalls
  getAdminRecalls: async (params?: {
    patient_id?: number;
    doctor_id?: number;
    status_filter?: RecallStatus;
    overdue_only?: boolean;
    next_7_days?: boolean;
  }): Promise<RecallResponse[]> => {
    const res = await api.get<RecallResponse[]>('/admin/recalls', { params });
    return res.data;
  },

  updateAdminRecallStatus: async (recallId: number, data: RecallStatusUpdateInput): Promise<RecallResponse> => {
    const res = await api.patch<RecallResponse>(`/admin/recalls/${recallId}/status`, data);
    return res.data;
  },

  // Doctor Recalls
  getDoctorRecalls: async (params?: {
    patient_id?: number;
    status_filter?: RecallStatus;
    overdue_only?: boolean;
    next_7_days?: boolean;
  }): Promise<RecallResponse[]> => {
    const res = await api.get<RecallResponse[]>('/doctor/recalls', { params });
    return res.data;
  },

  createDoctorRecall: async (patientId: number, data: RecallCreateInput): Promise<RecallResponse> => {
    const res = await api.post<RecallResponse>(`/doctor/patients/${patientId}/recalls`, data);
    return res.data;
  },

  updateDoctorRecallStatus: async (recallId: number, data: RecallStatusUpdateInput): Promise<RecallResponse> => {
    const res = await api.patch<RecallResponse>(`/doctor/recalls/${recallId}/status`, data);
    return res.data;
  },
};

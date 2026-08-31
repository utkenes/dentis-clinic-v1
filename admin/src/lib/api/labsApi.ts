import { apiClient as api } from './axios';
import {
  DentalLabCreateInput,
  DentalLabUpdateInput,
  DentalLabResponse,
  LabJobCreateInput,
  LabJobUpdateInput,
  LabJobStatusUpdateInput,
  LabJobResponse,
  LabJobMetricsResponse,
  LabJobStatus,
} from '../../types';

export const labsApi = {
  // Admin Lab Directory
  getDentalLabs: async (activeOnly: boolean = true): Promise<DentalLabResponse[]> => {
    const res = await api.get<DentalLabResponse[]>('/admin/labs', {
      params: { active_only: activeOnly },
    });
    return res.data;
  },

  createDentalLab: async (data: DentalLabCreateInput): Promise<DentalLabResponse> => {
    const res = await api.post<DentalLabResponse>('/admin/labs', data);
    return res.data;
  },

  updateDentalLab: async (labId: number, data: DentalLabUpdateInput): Promise<DentalLabResponse> => {
    const res = await api.patch<DentalLabResponse>(`/admin/labs/${labId}`, data);
    return res.data;
  },

  // Admin Lab Jobs List & Metrics & Status Update
  getAdminLabJobs: async (params?: {
    doctor_id?: number;
    patient_id?: number;
    status_filter?: LabJobStatus;
    overdue_only?: boolean;
  }): Promise<LabJobResponse[]> => {
    const res = await api.get<LabJobResponse[]>('/admin/lab-jobs', { params });
    return res.data;
  },

  getAdminLabJobMetrics: async (): Promise<LabJobMetricsResponse> => {
    const res = await api.get<LabJobMetricsResponse>('/admin/lab-jobs/metrics');
    return res.data;
  },

  updateAdminLabJobStatus: async (jobId: number, data: LabJobStatusUpdateInput): Promise<LabJobResponse> => {
    const res = await api.patch<LabJobResponse>(`/admin/lab-jobs/${jobId}/status`, data);
    return res.data;
  },

  // Doctor Lab Jobs
  getDoctorLabJobs: async (params?: {
    patient_id?: number;
    status_filter?: LabJobStatus;
    overdue_only?: boolean;
  }): Promise<LabJobResponse[]> => {
    const res = await api.get<LabJobResponse[]>('/doctor/lab-jobs', { params });
    return res.data;
  },

  getDoctorLabJobMetrics: async (): Promise<LabJobMetricsResponse> => {
    const res = await api.get<LabJobMetricsResponse>('/doctor/lab-jobs/metrics');
    return res.data;
  },

  createDoctorLabJob: async (data: LabJobCreateInput): Promise<LabJobResponse> => {
    const res = await api.post<LabJobResponse>('/doctor/lab-jobs', data);
    return res.data;
  },

  updateDoctorDraftLabJob: async (jobId: number, data: LabJobUpdateInput): Promise<LabJobResponse> => {
    const res = await api.patch<LabJobResponse>(`/doctor/lab-jobs/${jobId}`, data);
    return res.data;
  },

  updateDoctorLabJobStatus: async (jobId: number, data: LabJobStatusUpdateInput): Promise<LabJobResponse> => {
    const res = await api.patch<LabJobResponse>(`/doctor/lab-jobs/${jobId}/status`, data);
    return res.data;
  },
};

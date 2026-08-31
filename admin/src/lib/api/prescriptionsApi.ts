import { apiClient as api } from './axios';
import {
  PrescriptionCreateInput,
  PrescriptionUpdateInput,
  PrescriptionResponse,
  PrescriptionStatus,
} from '../../types';

export const prescriptionsApi = {
  createDraft: async (patientId: number, data: PrescriptionCreateInput): Promise<PrescriptionResponse> => {
    const res = await api.post<PrescriptionResponse>(`/doctor/patients/${patientId}/prescriptions`, data);
    return res.data;
  },

  getDoctorPatientPrescriptions: async (patientId: number, statusFilter?: PrescriptionStatus): Promise<PrescriptionResponse[]> => {
    const res = await api.get<PrescriptionResponse[]>(`/doctor/patients/${patientId}/prescriptions`, {
      params: { status_filter: statusFilter },
    });
    return res.data;
  },

  updateDraft: async (prescriptionId: number, data: PrescriptionUpdateInput): Promise<PrescriptionResponse> => {
    const res = await api.patch<PrescriptionResponse>(`/doctor/prescriptions/${prescriptionId}`, data);
    return res.data;
  },

  issuePrescription: async (prescriptionId: number): Promise<PrescriptionResponse> => {
    const res = await api.patch<PrescriptionResponse>(`/doctor/prescriptions/${prescriptionId}/issue`);
    return res.data;
  },

  cancelPrescription: async (prescriptionId: number): Promise<PrescriptionResponse> => {
    const res = await api.patch<PrescriptionResponse>(`/doctor/prescriptions/${prescriptionId}/cancel`);
    return res.data;
  },

  getPatientPrescriptions: async (): Promise<PrescriptionResponse[]> => {
    const res = await api.get<PrescriptionResponse[]>('/patient/prescriptions');
    return res.data;
  },
};

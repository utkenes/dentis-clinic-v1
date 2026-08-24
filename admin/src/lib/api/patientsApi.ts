import { apiClient } from './axios';
import { Patient, PatientPreference } from '../../types';

export interface PatientPreferenceUpdateInput {
  email_enabled?: boolean;
  sms_enabled?: boolean;
  in_app_enabled?: boolean;
  appointment_reminders_enabled?: boolean;
}

export const patientsApi = {
  getPatients: async (): Promise<Patient[]> => {
    const response = await apiClient.get<Patient[]>('/admin/patients');
    return response.data;
  },
  getPatientPreferences: async (patientId: number): Promise<PatientPreference> => {
    const response = await apiClient.get<PatientPreference>(`/admin/patients/${patientId}/preferences`);
    return response.data;
  },
  updatePatientPreferences: async (
    patientId: number,
    data: PatientPreferenceUpdateInput
  ): Promise<PatientPreference> => {
    const response = await apiClient.patch<PatientPreference>(`/admin/patients/${patientId}/preferences`, data);
    return response.data;
  },
};


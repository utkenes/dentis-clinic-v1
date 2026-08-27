import { apiClient } from './axios';
import { Patient, PatientPreference } from '../../types';

export interface PatientPreferenceUpdateInput {
  email_enabled?: boolean;
  sms_enabled?: boolean;
  in_app_enabled?: boolean;
  appointment_reminders_enabled?: boolean;
}

export interface PatientUpdateInput {
  first_name?: string;
  last_name?: string;
  phone?: string;
}

export const patientsApi = {
  getPatients: async (): Promise<Patient[]> => {
    const response = await apiClient.get<Patient[]>('/admin/patients');
    return response.data;
  },
  getMyProfile: async (): Promise<Patient> => {
    const response = await apiClient.get<Patient>('/patients/me');
    return response.data;
  },
  updateMyProfile: async (data: PatientUpdateInput): Promise<Patient> => {
    const response = await apiClient.patch<Patient>('/patients/me', data);
    return response.data;
  },
  getMyPreferences: async (): Promise<PatientPreference> => {
    const response = await apiClient.get<PatientPreference>('/patients/me/preferences');
    return response.data;
  },
  updateMyPreferences: async (data: PatientPreferenceUpdateInput): Promise<PatientPreference> => {
    const response = await apiClient.patch<PatientPreference>('/patients/me/preferences', data);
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

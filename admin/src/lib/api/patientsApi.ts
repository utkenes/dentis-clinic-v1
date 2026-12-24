import { apiClient } from './axios';
import { Patient, PatientPreference, Doctor, Service } from '../../types';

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

export interface SlotInfo {
  start_datetime: string;
  end_datetime: string;
}

export interface PatientAvailabilityResponse {
  date: string;
  clinic_id: number;
  doctor_id: number;
  service_id: number;
  duration_minutes: number;
  slots: SlotInfo[];
}

export const patientsApi = {
  getPatients: async (search?: string, skip?: number, limit?: number): Promise<Patient[]> => {
    const response = await apiClient.get<Patient[]>('/admin/patients', {
      params: { search, skip, limit },
    });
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
  getMyDoctors: async (): Promise<Doctor[]> => {
    const response = await apiClient.get<Doctor[]>('/patients/me/doctors');
    return response.data;
  },
  getMyServices: async (): Promise<Service[]> => {
    const response = await apiClient.get<Service[]>('/patients/me/services');
    return response.data;
  },
  getMyDoctorServices: async (doctorId: number): Promise<Service[]> => {
    const response = await apiClient.get<Service[]>(`/patients/me/doctors/${doctorId}/services`);
    return response.data;
  },

  getMyAvailability: async (
    doctorId: number,
    serviceId: number,
    dateStr: string
  ): Promise<PatientAvailabilityResponse> => {
    const response = await apiClient.get<PatientAvailabilityResponse>('/patients/me/availability', {
      params: { doctor_id: doctorId, service_id: serviceId, date: dateStr },
    });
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

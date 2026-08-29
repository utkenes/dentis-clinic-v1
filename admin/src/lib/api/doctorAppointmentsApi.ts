import { apiClient } from './axios';

export interface PatientSearchResult {
  id: number;
  first_name: string;
  last_name: string;
  phone: string;
  email?: string | null;
  date_of_birth?: string | null;
}

export interface QuickPatientCreateInput {
  first_name: string;
  last_name: string;
  phone: string;
  email?: string | null;
  date_of_birth?: string | null;
  notes?: string | null;
}

export interface DoctorSlotResponse {
  start_time: string;
  end_time: string;
  is_available: boolean;
}

export interface DoctorQuickAppointmentCreateInput {
  patient_id: number;
  service_id: number;
  date: string;
  start_time: string;
  notes?: string | null;
}

export interface DoctorQuickAppointmentResponse {
  id: number;
  clinic_id: number;
  doctor_id: number;
  patient_id: number;
  service_id: number;
  date: string;
  start_time: string;
  end_time: string;
  status: string;
  intake_status: string;
  notes?: string | null;
  created_at: string;
}

export const doctorAppointmentsApi = {
  searchPatients: async (query: string): Promise<PatientSearchResult[]> => {
    const response = await apiClient.get<PatientSearchResult[]>('/doctor/patients/search', {
      params: { q: query },
    });
    return response.data;
  },

  quickCreatePatient: async (input: QuickPatientCreateInput): Promise<PatientSearchResult> => {
    const response = await apiClient.post<PatientSearchResult>('/doctor/patients/quick-create', input);
    return response.data;
  },

  getDoctorAvailability: async (date: string, serviceId: number): Promise<DoctorSlotResponse[]> => {
    const response = await apiClient.get<DoctorSlotResponse[]>('/doctor/availability', {
      params: { date, service_id: serviceId },
    });
    return response.data;
  },

  createQuickAppointment: async (
    input: DoctorQuickAppointmentCreateInput
  ): Promise<DoctorQuickAppointmentResponse> => {
    const response = await apiClient.post<DoctorQuickAppointmentResponse>('/doctor/appointments', input);
    return response.data;
  },
};

import { apiClient as api } from './axios';
import {
  DoctorPatientListResponse,
  PatientOverview,
  Appointment,
  TreatmentPlan,
  ClinicalDocument,
  PatientIntake,
  PatientConsent,
  TimelineEvent,
  DocumentType,
} from '../../types';

export const doctorPatientsApi = {
  getDoctorPatients: async (params?: {
    q?: string;
    page?: number;
    page_size?: number;
    has_upcoming_appointment?: boolean;
  }): Promise<DoctorPatientListResponse> => {
    const res = await api.get<DoctorPatientListResponse>('/doctor/patients', { params });
    return res.data;
  },

  getPatientOverview: async (patientId: number): Promise<PatientOverview> => {
    const res = await api.get<PatientOverview>(`/doctor/patients/${patientId}`);
    return res.data;
  },

  getPatientAppointments: async (patientId: number): Promise<Appointment[]> => {
    const res = await api.get<Appointment[]>(`/doctor/patients/${patientId}/appointments`);
    return res.data;
  },

  getPatientClinicalHistory: async (
    patientId: number
  ): Promise<{ notes: any[]; procedures: any[] }> => {
    const res = await api.get<{ notes: any[]; procedures: any[] }>(
      `/doctor/patients/${patientId}/clinical-history`
    );
    return res.data;
  },

  getPatientTreatmentPlans: async (patientId: number): Promise<TreatmentPlan[]> => {
    const res = await api.get<TreatmentPlan[]>(`/doctor/patients/${patientId}/treatment-plans`);
    return res.data;
  },

  getPatientDocuments: async (
    patientId: number,
    documentType?: DocumentType
  ): Promise<ClinicalDocument[]> => {
    const res = await api.get<ClinicalDocument[]>(`/doctor/patients/${patientId}/documents`, {
      params: { document_type: documentType },
    });
    return res.data;
  },

  getPatientXRays: async (patientId: number): Promise<ClinicalDocument[]> => {
    const res = await api.get<ClinicalDocument[]>(`/doctor/patients/${patientId}/x-rays`);
    return res.data;
  },

  getPatientIntake: async (patientId: number): Promise<PatientIntake[]> => {
    const res = await api.get<PatientIntake[]>(`/doctor/patients/${patientId}/intake`);
    return res.data;
  },

  getPatientConsents: async (patientId: number): Promise<PatientConsent[]> => {
    const res = await api.get<PatientConsent[]>(`/doctor/patients/${patientId}/consents`);
    return res.data;
  },

  getPatientTimeline: async (patientId: number): Promise<TimelineEvent[]> => {
    const res = await api.get<TimelineEvent[]>(`/doctor/patients/${patientId}/timeline`);
    return res.data;
  },
};

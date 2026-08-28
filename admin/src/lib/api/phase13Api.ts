import { apiClient } from './axios';
import {
  PatientIntake,
  IntakeWarnings,
  ClinicalDocument,
  ConsentTemplate,
  PatientConsent,
  TimelineEvent,
  ConsentType,
} from '../../types';

// ==========================================
// 1. PATIENT INTAKE API
// ==========================================

export const getAppointmentIntake = async (appointmentId: number): Promise<PatientIntake> => {
  const response = await apiClient.get<PatientIntake>(`/patient/appointments/${appointmentId}/intake`);
  return response.data;
};

export const saveDraftIntake = async (
  appointmentId: number,
  payload: Record<string, any>
): Promise<PatientIntake> => {
  const response = await apiClient.put<PatientIntake>(
    `/patient/appointments/${appointmentId}/intake?is_submit=false`,
    payload
  );
  return response.data;
};

export const submitIntake = async (
  appointmentId: number,
  payload: Record<string, any>
): Promise<PatientIntake> => {
  const response = await apiClient.put<PatientIntake>(
    `/patient/appointments/${appointmentId}/intake?is_submit=true`,
    payload
  );
  return response.data;
};

export const getDoctorAppointmentIntake = async (
  appointmentId: number
): Promise<{ intake: PatientIntake; warnings: IntakeWarnings }> => {
  const response = await apiClient.get<{ intake: PatientIntake; warnings: IntakeWarnings }>(
    `/doctor/appointments/${appointmentId}/intake`
  );
  return response.data;
};

export const reviewDoctorAppointmentIntake = async (
  appointmentId: number
): Promise<PatientIntake> => {
  const response = await apiClient.patch<PatientIntake>(
    `/doctor/appointments/${appointmentId}/intake/review`
  );
  return response.data;
};

// ==========================================
// 2. CLINICAL DOCUMENTS API
// ==========================================

export const getPatientDocuments = async (params?: {
  document_type?: string;
  appointment_id?: number;
  date_from?: string;
  date_to?: string;
}): Promise<ClinicalDocument[]> => {
  const response = await apiClient.get<ClinicalDocument[]>('/patient/documents', { params });
  return response.data;
};

export const getDoctorPatientDocuments = async (
  patientId: number,
  params?: { document_type?: string; appointment_id?: number }
): Promise<ClinicalDocument[]> => {
  const response = await apiClient.get<ClinicalDocument[]>(`/doctor/patients/${patientId}/documents`, {
    params,
  });
  return response.data;
};

export const uploadDoctorClinicalDocument = async (
  patientId: number,
  formData: FormData
): Promise<ClinicalDocument> => {
  const response = await apiClient.post<ClinicalDocument>(
    `/doctor/patients/${patientId}/documents`,
    formData,
    {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    }
  );
  return response.data;
};

export const updateClinicalDocumentMetadata = async (
  documentId: number,
  data: { title?: string; description?: string; patient_visible?: boolean; tooth_number?: string }
): Promise<ClinicalDocument> => {
  const response = await apiClient.patch<ClinicalDocument>(`/doctor/documents/${documentId}`, data);
  return response.data;
};

export const deleteClinicalDocument = async (documentId: number): Promise<{ message: string }> => {
  const response = await apiClient.delete<{ message: string }>(`/doctor/documents/${documentId}`);
  return response.data;
};

export const getDocumentFileUrl = (documentId: number): string => {
  const token = localStorage.getItem('dentis_admin_token');
  const baseUrl = import.meta.env.VITE_API_URL || '/api/v1';
  return `${baseUrl}/documents/${documentId}/file${token ? `?token=${token}` : ''}`;
};

// ==========================================
// 3. DIGITAL CONSENTS API
// ==========================================

export const getAdminConsentTemplates = async (activeOnly: boolean = false): Promise<ConsentTemplate[]> => {
  const response = await apiClient.get<ConsentTemplate[]>('/admin/consent-templates', {
    params: { active_only: activeOnly },
  });
  return response.data;
};

export const createAdminConsentTemplate = async (data: {
  name: string;
  consent_type: ConsentType;
  content: string;
}): Promise<ConsentTemplate> => {
  const response = await apiClient.post<ConsentTemplate>('/admin/consent-templates', data);
  return response.data;
};

export const updateAdminConsentTemplate = async (
  id: number,
  data: { name?: string; content?: string; is_active?: boolean }
): Promise<ConsentTemplate> => {
  const response = await apiClient.patch<ConsentTemplate>(`/admin/consent-templates/${id}`, data);
  return response.data;
};

export const deactivateAdminConsentTemplate = async (id: number): Promise<{ message: string }> => {
  const response = await apiClient.delete<{ message: string }>(`/admin/consent-templates/${id}`);
  return response.data;
};

export const assignConsentToPatient = async (
  patientId: number,
  data: { template_id: number; appointment_id?: number }
): Promise<PatientConsent> => {
  const response = await apiClient.post<PatientConsent>(
    `/doctor/patients/${patientId}/consents/assign`,
    data
  );
  return response.data;
};

export const getPatientConsents = async (status?: string): Promise<PatientConsent[]> => {
  const response = await apiClient.get<PatientConsent[]>('/patient/consents', {
    params: { status },
  });
  return response.data;
};

export const respondToPatientConsent = async (
  consentId: number,
  data: { action: 'ACCEPT' | 'DECLINE'; patient_name_snapshot?: string }
): Promise<PatientConsent> => {
  const response = await apiClient.post<PatientConsent>(`/patient/consents/${consentId}/respond`, data);
  return response.data;
};

// ==========================================
// 4. PATIENT TIMELINE API
// ==========================================

export const getDoctorPatientTimeline = async (patientId: number): Promise<TimelineEvent[]> => {
  const response = await apiClient.get<TimelineEvent[]>(`/doctor/patients/${patientId}/timeline`);
  return response.data;
};

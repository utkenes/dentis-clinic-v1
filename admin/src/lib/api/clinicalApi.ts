import { apiClient } from './axios';
import {
  ClinicalRecord,
  ToothFinding,
  ToothFindingCreate,
  ToothFindingUpdate,
  TreatmentPlan,
  TreatmentPlanCreate,
  TreatmentPlanUpdate,
  TreatmentPlanItem,
  TreatmentPlanItemCreate,
  TreatmentPlanItemUpdate,
  ClinicalProcedure,
  ClinicalProcedureCreate,
  ClinicalNote,
  ClinicalNoteCreate,
  ClinicalNoteUpdate,
  ClinicalHistoryResponse,
} from '../../types/clinical';

export const clinicalApi = {
  getClinicalRecord: async (patientId: number): Promise<ClinicalRecord> => {
    const res = await apiClient.get<ClinicalRecord>(`/admin/patients/${patientId}/clinical-record`);
    return res.data;
  },

  getOdontogramFindings: async (patientId: number): Promise<ToothFinding[]> => {
    const res = await apiClient.get<ToothFinding[]>(`/admin/patients/${patientId}/odontogram`);
    return res.data;
  },

  createToothFinding: async (patientId: number, data: ToothFindingCreate): Promise<ToothFinding> => {
    const res = await apiClient.post<ToothFinding>(`/admin/patients/${patientId}/odontogram/findings`, data);
    return res.data;
  },

  updateToothFinding: async (
    patientId: number,
    findingId: number,
    data: ToothFindingUpdate
  ): Promise<ToothFinding> => {
    const res = await apiClient.patch<ToothFinding>(
      `/admin/patients/${patientId}/odontogram/findings/${findingId}`,
      data
    );
    return res.data;
  },

  deleteToothFinding: async (patientId: number, findingId: number): Promise<void> => {
    await apiClient.delete(`/admin/patients/${patientId}/odontogram/findings/${findingId}`);
  },

  getTreatmentPlans: async (patientId: number): Promise<TreatmentPlan[]> => {
    const res = await apiClient.get<TreatmentPlan[]>(`/admin/patients/${patientId}/treatment-plans`);
    return res.data;
  },

  createTreatmentPlan: async (patientId: number, data: TreatmentPlanCreate): Promise<TreatmentPlan> => {
    const res = await apiClient.post<TreatmentPlan>(`/admin/patients/${patientId}/treatment-plans`, data);
    return res.data;
  },

  updateTreatmentPlan: async (
    patientId: number,
    planId: number,
    data: TreatmentPlanUpdate
  ): Promise<TreatmentPlan> => {
    const res = await apiClient.patch<TreatmentPlan>(
      `/admin/patients/${patientId}/treatment-plans/${planId}`,
      data
    );
    return res.data;
  },

  addTreatmentPlanItem: async (
    patientId: number,
    planId: number,
    data: TreatmentPlanItemCreate
  ): Promise<TreatmentPlanItem> => {
    const res = await apiClient.post<TreatmentPlanItem>(
      `/admin/patients/${patientId}/treatment-plans/${planId}/items`,
      data
    );
    return res.data;
  },

  updateTreatmentPlanItem: async (
    patientId: number,
    planId: number,
    itemId: number,
    data: TreatmentPlanItemUpdate
  ): Promise<TreatmentPlanItem> => {
    const res = await apiClient.patch<TreatmentPlanItem>(
      `/admin/patients/${patientId}/treatment-plans/${planId}/items/${itemId}`,
      data
    );
    return res.data;
  },

  deleteTreatmentPlanItem: async (patientId: number, planId: number, itemId: number): Promise<void> => {
    await apiClient.delete(`/admin/patients/${patientId}/treatment-plans/${planId}/items/${itemId}`);
  },

  getClinicalProcedures: async (patientId: number): Promise<ClinicalProcedure[]> => {
    const res = await apiClient.get<ClinicalProcedure[]>(`/admin/patients/${patientId}/procedures`);
    return res.data;
  },

  recordClinicalProcedure: async (
    patientId: number,
    data: ClinicalProcedureCreate
  ): Promise<ClinicalProcedure> => {
    const res = await apiClient.post<ClinicalProcedure>(`/admin/patients/${patientId}/procedures`, data);
    return res.data;
  },

  getClinicalNotes: async (patientId: number): Promise<ClinicalNote[]> => {
    const res = await apiClient.get<ClinicalNote[]>(`/admin/patients/${patientId}/clinical-notes`);
    return res.data;
  },

  createClinicalNote: async (patientId: number, data: ClinicalNoteCreate): Promise<ClinicalNote> => {
    const res = await apiClient.post<ClinicalNote>(`/admin/patients/${patientId}/clinical-notes`, data);
    return res.data;
  },

  updateClinicalNote: async (
    patientId: number,
    noteId: number,
    data: ClinicalNoteUpdate
  ): Promise<ClinicalNote> => {
    const res = await apiClient.patch<ClinicalNote>(
      `/admin/patients/${patientId}/clinical-notes/${noteId}`,
      data
    );
    return res.data;
  },

  getClinicalHistory: async (patientId: number): Promise<ClinicalHistoryResponse> => {
    const res = await apiClient.get<ClinicalHistoryResponse>(`/admin/patients/${patientId}/clinical-history`);
    return res.data;
  },
};

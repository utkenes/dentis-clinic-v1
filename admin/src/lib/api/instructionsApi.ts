import { apiClient as api } from './axios';
import {
  InstructionTemplateCreateInput,
  InstructionTemplateUpdateInput,
  InstructionTemplateResponse,
  PatientInstructionCreateInput,
  PatientInstructionResponse,
} from '../../types';

export const instructionsApi = {
  // Admin Template CRUD
  getAdminTemplates: async (activeOnly: boolean = true): Promise<InstructionTemplateResponse[]> => {
    const res = await api.get<InstructionTemplateResponse[]>('/admin/instruction-templates', {
      params: { active_only: activeOnly },
    });
    return res.data;
  },

  createTemplate: async (data: InstructionTemplateCreateInput): Promise<InstructionTemplateResponse> => {
    const res = await api.post<InstructionTemplateResponse>('/admin/instruction-templates', data);
    return res.data;
  },

  updateTemplate: async (templateId: number, data: InstructionTemplateUpdateInput): Promise<InstructionTemplateResponse> => {
    const res = await api.patch<InstructionTemplateResponse>(`/admin/instruction-templates/${templateId}`, data);
    return res.data;
  },

  deleteTemplate: async (templateId: number): Promise<void> => {
    await api.delete(`/admin/instruction-templates/${templateId}`);
  },

  // Doctor Patient Instructions
  getDoctorTemplates: async (): Promise<InstructionTemplateResponse[]> => {
    const res = await api.get<InstructionTemplateResponse[]>('/doctor/instruction-templates');
    return res.data;
  },

  issueInstruction: async (patientId: number, data: PatientInstructionCreateInput): Promise<PatientInstructionResponse> => {
    const res = await api.post<PatientInstructionResponse>(`/doctor/patients/${patientId}/instructions`, data);
    return res.data;
  },

  getDoctorPatientInstructions: async (patientId: number): Promise<PatientInstructionResponse[]> => {
    const res = await api.get<PatientInstructionResponse[]>(`/doctor/patients/${patientId}/instructions`);
    return res.data;
  },

  // Patient Self Instructions
  getPatientInstructions: async (): Promise<PatientInstructionResponse[]> => {
    const res = await api.get<PatientInstructionResponse[]>('/patient/instructions');
    return res.data;
  },
};

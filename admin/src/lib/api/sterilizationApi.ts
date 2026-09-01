import { apiClient as api } from './axios';
import {
  InstrumentSet,
  InstrumentSetUsage,
  SterilizationCycle,
  SterilizationSummary,
  InstrumentSetStatus,
  SterilizationCycleStatus,
} from '../../types/inventory';

export const sterilizationApi = {
  // Summary
  getSummary: async (): Promise<SterilizationSummary> => {
    const res = await api.get<SterilizationSummary>('/admin/sterilization/summary');
    return res.data;
  },

  // Instrument Sets
  getInstrumentSets: async (params?: { status?: InstrumentSetStatus; search?: string; include_inactive?: boolean }): Promise<InstrumentSet[]> => {
    const res = await api.get<InstrumentSet[]>('/admin/instrument-sets', { params });
    return res.data;
  },

  createInstrumentSet: async (data: { name: string; code: string; set_type?: string; notes?: string }): Promise<InstrumentSet> => {
    const res = await api.post<InstrumentSet>('/admin/instrument-sets', data);
    return res.data;
  },

  getInstrumentSetDetail: async (id: number): Promise<InstrumentSet> => {
    const res = await api.get<InstrumentSet>(`/admin/instrument-sets/${id}`);
    return res.data;
  },

  updateInstrumentSet: async (id: number, data: Partial<InstrumentSet>): Promise<InstrumentSet> => {
    const res = await api.patch<InstrumentSet>(`/admin/instrument-sets/${id}`, data);
    return res.data;
  },

  // Sterilization Cycles
  getCycles: async (params?: { status?: SterilizationCycleStatus }): Promise<SterilizationCycle[]> => {
    const res = await api.get<SterilizationCycle[]>('/admin/sterilization/cycles', { params });
    return res.data;
  },

  createCycle: async (data: { cycle_code: string; device_name?: string; instrument_set_ids?: number[]; notes?: string }): Promise<SterilizationCycle> => {
    const res = await api.post<SterilizationCycle>('/admin/sterilization/cycles', data);
    return res.data;
  },

  getCycleDetail: async (id: number): Promise<SterilizationCycle> => {
    const res = await api.get<SterilizationCycle>(`/admin/sterilization/cycles/${id}`);
    return res.data;
  },

  addSetToCycle: async (cycleId: number, setId: number): Promise<SterilizationCycle> => {
    const res = await api.post<SterilizationCycle>(`/admin/sterilization/cycles/${cycleId}/items/${setId}`);
    return res.data;
  },

  removeSetFromCycle: async (cycleId: number, setId: number): Promise<SterilizationCycle> => {
    const res = await api.delete<SterilizationCycle>(`/admin/sterilization/cycles/${cycleId}/items/${setId}`);
    return res.data;
  },

  startCycle: async (id: number): Promise<SterilizationCycle> => {
    const res = await api.patch<SterilizationCycle>(`/admin/sterilization/cycles/${id}/start`);
    return res.data;
  },

  completeCycle: async (id: number): Promise<SterilizationCycle> => {
    const res = await api.patch<SterilizationCycle>(`/admin/sterilization/cycles/${id}/complete`);
    return res.data;
  },

  failCycle: async (id: number): Promise<SterilizationCycle> => {
    const res = await api.patch<SterilizationCycle>(`/admin/sterilization/cycles/${id}/fail`);
    return res.data;
  },

  // Doctor Sterile Instrument Workflows
  getAvailableSterileSets: async (): Promise<InstrumentSet[]> => {
    const res = await api.get<InstrumentSet[]>('/doctor/available-sterile-sets');
    return res.data;
  },

  assignSetToAppointment: async (appointmentId: number, data: { instrument_set_id: number; patient_id: number }): Promise<InstrumentSetUsage> => {
    const res = await api.post<InstrumentSetUsage>(`/doctor/appointments/${appointmentId}/instrument-set`, data);
    return res.data;
  },

  getAppointmentInstrumentSets: async (appointmentId: number): Promise<InstrumentSetUsage[]> => {
    const res = await api.get<InstrumentSetUsage[]>(`/doctor/appointments/${appointmentId}/instrument-set`);
    return res.data;
  },

  completeSetUsage: async (appointmentId: number, usageId: number): Promise<InstrumentSetUsage> => {
    const res = await api.patch<InstrumentSetUsage>(`/doctor/appointments/${appointmentId}/instrument-set/${usageId}/complete`);
    return res.data;
  },
};

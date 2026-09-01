import { apiClient as api } from './axios';
import {
  OperationsBoard,
  OperationalAppointment,
  TreatmentRoom,
  TreatmentRoomCreateInput,
  TreatmentRoomUpdateInput,
  DoctorTodayResponse,
} from '../../types/phase15';

export const phase15Api = {
  // Operations Board
  getOperationsBoard: async (date?: string): Promise<OperationsBoard> => {
    const params = date ? { target_date: date } : {};
    const res = await api.get<OperationsBoard>('/admin/operations/today', { params });
    return res.data;
  },

  checkInPatient: async (id: number, arrival_note?: string): Promise<OperationalAppointment> => {
    const res = await api.post<OperationalAppointment>(`/admin/appointments/${id}/check-in`, { arrival_note });
    return res.data;
  },

  moveToWaiting: async (id: number, arrival_note?: string): Promise<OperationalAppointment> => {
    const res = await api.patch<OperationalAppointment>(`/admin/appointments/${id}/waiting`, { arrival_note });
    return res.data;
  },

  assignTreatmentRoom: async (id: number, treatment_room_id?: number | null): Promise<OperationalAppointment> => {
    const res = await api.patch<OperationalAppointment>(`/admin/appointments/${id}/room`, { treatment_room_id });
    return res.data;
  },

  markNoShow: async (id: number, arrival_note?: string): Promise<OperationalAppointment> => {
    const res = await api.patch<OperationalAppointment>(`/admin/appointments/${id}/no-show`, { arrival_note });
    return res.data;
  },

  cancelAppointmentOp: async (id: number, arrival_note?: string): Promise<OperationalAppointment> => {
    const res = await api.patch<OperationalAppointment>(`/admin/appointments/${id}/cancel`, { arrival_note });
    return res.data;
  },

  // Treatment Rooms
  getTreatmentRooms: async (include_inactive = false): Promise<TreatmentRoom[]> => {
    const res = await api.get<TreatmentRoom[]>('/admin/treatment-rooms', {
      params: { include_inactive },
    });
    return res.data;
  },

  createTreatmentRoom: async (data: TreatmentRoomCreateInput): Promise<TreatmentRoom> => {
    const res = await api.post<TreatmentRoom>('/admin/treatment-rooms', data);
    return res.data;
  },

  updateTreatmentRoom: async (id: number, data: TreatmentRoomUpdateInput): Promise<TreatmentRoom> => {
    const res = await api.patch<TreatmentRoom>(`/admin/treatment-rooms/${id}`, data);
    return res.data;
  },

  // Doctor Chairside
  getDoctorToday: async (date?: string): Promise<DoctorTodayResponse> => {
    const params = date ? { target_date: date } : {};
    const res = await api.get<DoctorTodayResponse>('/doctor/today', { params });
    return res.data;
  },

  doctorStartTreatment: async (id: number): Promise<OperationalAppointment> => {
    const res = await api.patch<OperationalAppointment>(`/doctor/appointments/${id}/start-treatment`);
    return res.data;
  },

  doctorCompleteTreatment: async (id: number): Promise<OperationalAppointment> => {
    const res = await api.patch<OperationalAppointment>(`/doctor/appointments/${id}/complete`);
    return res.data;
  },
};

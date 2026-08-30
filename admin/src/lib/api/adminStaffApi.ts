import { apiClient as api } from './axios';
import { StaffListItem, StaffCreateInput, StaffUpdateInput } from '../../types';

export const adminStaffApi = {
  getStaffList: async (): Promise<StaffListItem[]> => {
    const res = await api.get<StaffListItem[]>('/admin/users/staff');
    return res.data;
  },

  getStaffDetail: async (staffId: number): Promise<StaffListItem> => {
    const res = await api.get<StaffListItem>(`/admin/users/staff/${staffId}`);
    return res.data;
  },

  createStaff: async (data: StaffCreateInput): Promise<StaffListItem> => {
    const res = await api.post<StaffListItem>('/admin/users/staff', data);
    return res.data;
  },

  updateStaff: async (staffId: number, data: StaffUpdateInput): Promise<StaffListItem> => {
    const res = await api.patch<StaffListItem>(`/admin/users/staff/${staffId}`, data);
    return res.data;
  },

  updateStaffStatus: async (staffId: number, is_active: boolean): Promise<StaffListItem> => {
    const res = await api.patch<StaffListItem>(`/admin/users/staff/${staffId}/status`, { is_active });
    return res.data;
  },

  resetStaffPassword: async (staffId: number, new_password: string): Promise<StaffListItem> => {
    const res = await api.post<StaffListItem>(`/admin/users/staff/${staffId}/reset-password`, { new_password });
    return res.data;
  },
};

import { apiClient } from './axios';
import {
  DoctorSchedule,
  DoctorTimeOff,
  ScheduleCreateInput,
  TimeOffCreateInput,
  TimeOffUpdateInput,
} from '../../types';

export const schedulesApi = {
  getDoctorSchedules: async (doctorId: number): Promise<DoctorSchedule[]> => {
    const response = await apiClient.get<DoctorSchedule[]>(`/admin/doctors/${doctorId}/schedules`);
    return response.data;
  },
  createSchedule: async (doctorId: number, data: ScheduleCreateInput): Promise<DoctorSchedule> => {
    const response = await apiClient.post<DoctorSchedule>(`/admin/doctors/${doctorId}/schedules`, data);
    return response.data;
  },
  deleteSchedule: async (scheduleId: number): Promise<void> => {
    await apiClient.delete(`/admin/doctors/schedules/${scheduleId}`);
  },
  getDoctorTimeOff: async (doctorId: number): Promise<DoctorTimeOff[]> => {
    const response = await apiClient.get<DoctorTimeOff[]>(`/admin/doctors/${doctorId}/time-off`);
    return response.data;
  },
  createTimeOff: async (doctorId: number, data: TimeOffCreateInput): Promise<DoctorTimeOff> => {
    const response = await apiClient.post<DoctorTimeOff>(`/admin/doctors/${doctorId}/time-off`, data);
    return response.data;
  },
  updateTimeOff: async (timeOffId: number, data: TimeOffUpdateInput): Promise<DoctorTimeOff> => {
    const response = await apiClient.patch<DoctorTimeOff>(`/admin/doctors/time-off/${timeOffId}`, data);
    return response.data;
  },
  deleteTimeOff: async (timeOffId: number): Promise<void> => {
    await apiClient.delete(`/admin/doctors/time-off/${timeOffId}`);
  },
};

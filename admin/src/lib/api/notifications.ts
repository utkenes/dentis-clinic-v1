import { apiClient } from './axios';
import { Notification, NotificationFilter } from '../../types';

export const getAdminNotifications = async (filters?: NotificationFilter): Promise<Notification[]> => {
  const response = await apiClient.get<Notification[]>('/admin/notifications', {
    params: filters,
  });
  return response.data;
};

export const retryNotification = async (id: number): Promise<Notification> => {
  const response = await apiClient.post<Notification>(`/admin/notifications/${id}/retry`);
  return response.data;
};

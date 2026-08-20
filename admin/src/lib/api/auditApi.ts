import { apiClient } from './axios';
import { AuditLog } from '../../types';

export interface AuditLogFilterParams {
  action?: string;
  entity_type?: string;
  actor_user_id?: number;
  date_from?: string;
  date_to?: string;
}

export const auditApi = {
  getAuditLogs: async (params?: AuditLogFilterParams): Promise<AuditLog[]> => {
    const response = await apiClient.get<AuditLog[]>('/admin/audit-logs', { params });
    return response.data;
  },
};

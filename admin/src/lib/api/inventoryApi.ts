import { apiClient as api } from './axios';
import {
  InventoryItem,
  InventoryLot,
  StockMovement,
  ProcedureMaterialUsage,
  InventorySummary,
  InventoryCategory,
} from '../../types/inventory';

export const inventoryApi = {
  // Admin & Staff Inventory
  getSummary: async (): Promise<InventorySummary> => {
    const res = await api.get<InventorySummary>('/admin/inventory/summary');
    return res.data;
  },

  getItems: async (params?: { category?: InventoryCategory; search?: string; include_inactive?: boolean }): Promise<InventoryItem[]> => {
    const res = await api.get<InventoryItem[]>('/admin/inventory/items', { params });
    return res.data;
  },

  createItem: async (data: Partial<InventoryItem>): Promise<InventoryItem> => {
    const res = await api.post<InventoryItem>('/admin/inventory/items', data);
    return res.data;
  },

  getItemDetail: async (id: number): Promise<InventoryItem> => {
    const res = await api.get<InventoryItem>(`/admin/inventory/items/${id}`);
    return res.data;
  },

  updateItem: async (id: number, data: Partial<InventoryItem>): Promise<InventoryItem> => {
    const res = await api.patch<InventoryItem>(`/admin/inventory/items/${id}`, data);
    return res.data;
  },

  recordStockIn: async (id: number, data: { quantity: number; lot_id?: number; lot_number?: string; expiration_date?: string; reason?: string }): Promise<StockMovement> => {
    const res = await api.post<StockMovement>(`/admin/inventory/items/${id}/stock-in`, data);
    return res.data;
  },

  recordStockAdjustment: async (id: number, data: { quantity: number; direction: 'IN' | 'OUT'; lot_id?: number; reason?: string }): Promise<StockMovement> => {
    const res = await api.post<StockMovement>(`/admin/inventory/items/${id}/adjust`, data);
    return res.data;
  },

  recordStockWaste: async (id: number, data: { quantity: number; lot_id?: number; reason?: string }): Promise<StockMovement> => {
    const res = await api.post<StockMovement>(`/admin/inventory/items/${id}/waste`, data);
    return res.data;
  },

  getLots: async (params?: { inventory_item_id?: number; include_inactive?: boolean }): Promise<InventoryLot[]> => {
    const res = await api.get<InventoryLot[]>('/admin/inventory/lots', { params });
    return res.data;
  },

  createLot: async (data: { inventory_item_id: number; lot_number: string; expiration_date?: string; initial_stock?: number; notes?: string }): Promise<InventoryLot> => {
    const res = await api.post<InventoryLot>('/admin/inventory/lots', data);
    return res.data;
  },

  disposeLot: async (lotId: number): Promise<StockMovement> => {
    const res = await api.post<StockMovement>(`/admin/inventory/lots/${lotId}/dispose`);
    return res.data;
  },

  getMovements: async (params?: { inventory_item_id?: number; limit?: number }): Promise<StockMovement[]> => {
    const res = await api.get<StockMovement[]>('/admin/inventory/movements', { params });
    return res.data;
  },

  // Doctor Clinical Material Usage
  getAvailableMaterials: async (): Promise<InventoryItem[]> => {
    const res = await api.get<InventoryItem[]>('/doctor/available-materials');
    return res.data;
  },

  recordMaterialUsage: async (appointmentId: number, data: { patient_id: number; inventory_item_id: number; lot_id?: number; quantity: number }): Promise<ProcedureMaterialUsage> => {
    const res = await api.post<ProcedureMaterialUsage>(`/doctor/appointments/${appointmentId}/material-usage`, data);
    return res.data;
  },

  getAppointmentMaterialUsages: async (appointmentId: number): Promise<ProcedureMaterialUsage[]> => {
    const res = await api.get<ProcedureMaterialUsage[]>(`/doctor/appointments/${appointmentId}/material-usage`);
    return res.data;
  },
};

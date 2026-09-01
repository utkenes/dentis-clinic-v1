export type InventoryCategory =
  | 'ANESTHETIC'
  | 'COMPOSITE'
  | 'BONDING'
  | 'CEMENT'
  | 'IMPLANT_COMPONENT'
  | 'ENDODONTIC'
  | 'DISPOSABLE'
  | 'PPE'
  | 'IMPRESSION_MATERIAL'
  | 'PROPHY'
  | 'SURGICAL'
  | 'OTHER';

export type InventoryUnit =
  | 'PIECE'
  | 'BOX'
  | 'PACK'
  | 'ML'
  | 'GRAM'
  | 'CARTRIDGE'
  | 'SYRINGE'
  | 'BOTTLE'
  | 'SET'
  | 'OTHER';

export type StockMovementType =
  | 'STOCK_IN'
  | 'USAGE'
  | 'ADJUSTMENT_IN'
  | 'ADJUSTMENT_OUT'
  | 'WASTE'
  | 'EXPIRED'
  | 'RETURN';

export type InstrumentSetStatus =
  | 'STERILE_READY'
  | 'IN_USE'
  | 'USED_DIRTY'
  | 'AWAITING_STERILIZATION'
  | 'STERILIZING'
  | 'OUT_OF_SERVICE';

export type SterilizationCycleStatus =
  | 'PLANNED'
  | 'RUNNING'
  | 'COMPLETED'
  | 'FAILED'
  | 'CANCELLED';

export interface InventoryLot {
  id: number;
  clinic_id: number;
  inventory_item_id: number;
  lot_number: string;
  expiration_date?: string | null;
  received_at?: string | null;
  current_stock: number;
  is_active: boolean;
  is_expired?: boolean;
  expires_within_30_days?: boolean;
  notes?: string | null;
  created_at: string;
  updated_at: string;
}

export interface InventoryItem {
  id: number;
  clinic_id: number;
  name: string;
  sku?: string | null;
  category: InventoryCategory;
  unit: InventoryUnit;
  minimum_stock_level?: number | null;
  current_stock: number;
  tracks_lot: boolean;
  tracks_expiration: boolean;
  is_active: boolean;
  is_low_stock?: boolean;
  is_out_of_stock?: boolean;
  notes?: string | null;
  created_at: string;
  updated_at: string;
  lots?: InventoryLot[];
}

export interface StockMovement {
  id: number;
  clinic_id: number;
  inventory_item_id: number;
  inventory_item_name?: string;
  lot_id?: number | null;
  lot_number?: string | null;
  movement_type: StockMovementType;
  quantity: number;
  reason?: string | null;
  appointment_id?: number | null;
  procedure_id?: number | null;
  created_by_user_id?: number | null;
  created_at: string;
}

export interface ProcedureMaterialUsage {
  id: number;
  clinic_id: number;
  patient_id: number;
  appointment_id?: number | null;
  procedure_id?: number | null;
  inventory_item_id: number;
  inventory_item_name?: string;
  inventory_unit?: InventoryUnit;
  lot_id?: number | null;
  lot_number?: string | null;
  quantity: number;
  recorded_by_user_id?: number | null;
  created_at: string;
}

export interface InventorySummary {
  total_active_items: number;
  low_stock_count: number;
  out_of_stock_count: number;
  expiring_within_30_days_count: number;
  expired_lots_count: number;
  recent_movements: StockMovement[];
}

export interface InstrumentSet {
  id: number;
  clinic_id: number;
  name: string;
  code: string;
  set_type?: string | null;
  status: InstrumentSetStatus;
  is_active: boolean;
  notes?: string | null;
  created_at: string;
  updated_at: string;
}

export interface InstrumentSetUsage {
  id: number;
  clinic_id: number;
  instrument_set_id: number;
  instrument_set_name?: string;
  instrument_set_code?: string;
  patient_id: number;
  appointment_id: number;
  procedure_id?: number | null;
  used_by_doctor_id?: number | null;
  started_at: string;
  completed_at?: string | null;
  created_by_user_id?: number | null;
  created_at: string;
}

export interface SterilizationCycleItem {
  id: number;
  clinic_id: number;
  sterilization_cycle_id: number;
  instrument_set_id: number;
  created_at: string;
  instrument_set?: InstrumentSet;
}

export interface SterilizationCycle {
  id: number;
  clinic_id: number;
  cycle_code: string;
  device_name?: string | null;
  started_at?: string | null;
  completed_at?: string | null;
  status: SterilizationCycleStatus;
  created_by_user_id?: number | null;
  verified_by_user_id?: number | null;
  notes?: string | null;
  created_at: string;
  updated_at: string;
  items: SterilizationCycleItem[];
}

export interface SterilizationSummary {
  sterile_ready_count: number;
  in_use_count: number;
  used_dirty_count: number;
  awaiting_sterilization_count: number;
  sterilizing_count: number;
  out_of_service_count: number;
  active_cycles_count: number;
  failed_cycles_count: number;
}

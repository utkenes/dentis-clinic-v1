import { render, screen, waitFor } from '@testing-library/react';
import { BrowserRouter } from 'react-router-dom';
import { vi, describe, it, expect, beforeEach } from 'vitest';
import { AdminInventoryDashboardPage } from '../pages/admin/AdminInventoryDashboardPage';
import { AdminSterilizationDashboardPage } from '../pages/admin/AdminSterilizationDashboardPage';
import { AdminInstrumentSetsPage } from '../pages/admin/AdminInstrumentSetsPage';
import { inventoryApi } from '../lib/api/inventoryApi';
import { sterilizationApi } from '../lib/api/sterilizationApi';
import {
  InventorySummary,
  InventoryItem,
  SterilizationSummary,
  SterilizationCycle,
  InstrumentSet,
} from '../types/inventory';

vi.mock('../lib/api/inventoryApi');
vi.mock('../lib/api/sterilizationApi');

describe('Phase 16 Inventory, Materials & Sterilization Suite', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  const mockInventorySummary: InventorySummary = {
    total_active_items: 15,
    low_stock_count: 3,
    out_of_stock_count: 1,
    expiring_within_30_days_count: 2,
    expired_lots_count: 1,
    recent_movements: [
      {
        id: 1,
        clinic_id: 1,
        inventory_item_id: 10,
        inventory_item_name: 'Ultracain Anestezi',
        movement_type: 'STOCK_IN',
        quantity: 50,
        reason: 'Tedarikçi Girişi',
        created_at: '2026-09-01T10:00:00Z',
      },
    ],
  };

  const mockItems: InventoryItem[] = [
    {
      id: 10,
      clinic_id: 1,
      name: 'Ultracain Anestezi',
      sku: 'ANEST-01',
      category: 'ANESTHETIC',
      unit: 'CARTRIDGE',
      minimum_stock_level: 10,
      current_stock: 50,
      tracks_lot: true,
      tracks_expiration: true,
      is_active: true,
      created_at: '2026-09-01T10:00:00Z',
      updated_at: '2026-09-01T10:00:00Z',
    },
    {
      id: 11,
      clinic_id: 1,
      name: 'Filtek Z250 A2',
      sku: 'COMP-A2',
      category: 'COMPOSITE',
      unit: 'SYRINGE',
      minimum_stock_level: 5,
      current_stock: 2,
      tracks_lot: true,
      tracks_expiration: true,
      is_active: true,
      created_at: '2026-09-01T10:00:00Z',
      updated_at: '2026-09-01T10:00:00Z',
    },
  ];

  const mockSterilizationSummary: SterilizationSummary = {
    sterile_ready_count: 5,
    in_use_count: 2,
    used_dirty_count: 1,
    awaiting_sterilization_count: 1,
    sterilizing_count: 1,
    out_of_service_count: 0,
    active_cycles_count: 1,
    failed_cycles_count: 0,
  };

  const mockInstrumentSets: InstrumentSet[] = [
    {
      id: 101,
      clinic_id: 1,
      name: 'Muayene Seti 01',
      code: 'MUAYENE-01',
      set_type: 'Muayene',
      status: 'STERILE_READY',
      is_active: true,
      created_at: '2026-09-01T10:00:00Z',
      updated_at: '2026-09-01T10:00:00Z',
    },
    {
      id: 102,
      clinic_id: 1,
      name: 'Cerrahi İmplant Seti 01',
      code: 'SURG-01',
      set_type: 'Cerrahi',
      status: 'IN_USE',
      is_active: true,
      created_at: '2026-09-01T10:00:00Z',
      updated_at: '2026-09-01T10:00:00Z',
    },
  ];

  const mockCycles: SterilizationCycle[] = [
    {
      id: 201,
      clinic_id: 1,
      cycle_code: 'CYC-2026-001',
      device_name: 'Autoclave Tuttnauer',
      status: 'RUNNING',
      created_at: '2026-09-01T10:00:00Z',
      updated_at: '2026-09-01T10:00:00Z',
      items: [
        {
          id: 1,
          clinic_id: 1,
          sterilization_cycle_id: 201,
          instrument_set_id: 101,
          created_at: '2026-09-01T10:00:00Z',
          instrument_set: mockInstrumentSets[0],
        },
      ],
    },
  ];

  it('renders Admin Inventory Dashboard Page with summary KPI cards and item table', async () => {
    vi.mocked(inventoryApi.getSummary).mockResolvedValue(mockInventorySummary);
    vi.mocked(inventoryApi.getItems).mockResolvedValue(mockItems);

    render(
      <BrowserRouter>
        <AdminInventoryDashboardPage />
      </BrowserRouter>
    );

    await waitFor(() => {
      expect(screen.getByText('Stok & Malzeme Envanteri')).toBeInTheDocument();
      expect(screen.getByText('Ultracain Anestezi')).toBeInTheDocument();
      expect(screen.getByText('Filtek Z250 A2')).toBeInTheDocument();
      expect(screen.getByText('Yeni Malzeme Ekle')).toBeInTheDocument();
    });
  });

  it('renders Admin Sterilization Dashboard Page with cycle status breakdown', async () => {
    vi.mocked(sterilizationApi.getSummary).mockResolvedValue(mockSterilizationSummary);
    vi.mocked(sterilizationApi.getCycles).mockResolvedValue(mockCycles);
    vi.mocked(sterilizationApi.getInstrumentSets).mockResolvedValue(mockInstrumentSets);

    render(
      <BrowserRouter>
        <AdminSterilizationDashboardPage />
      </BrowserRouter>
    );

    await waitFor(() => {
      expect(screen.getByText('Sterilizasyon Operasyonları & Otoklav Takibi')).toBeInTheDocument();
      expect(screen.getByText('CYC-2026-001')).toBeInTheDocument();
      expect(screen.getByText('Sterilizasyon Başarılı (Tamamla)')).toBeInTheDocument();
    });
  });

  it('renders Admin Instrument Sets Catalog Page and lists sets', async () => {
    vi.mocked(sterilizationApi.getInstrumentSets).mockResolvedValue(mockInstrumentSets);

    render(
      <BrowserRouter>
        <AdminInstrumentSetsPage />
      </BrowserRouter>
    );

    await waitFor(() => {
      expect(screen.getByRole('heading', { name: /Klinik Alet Setleri Kataloğu/i })).toBeInTheDocument();
      expect(screen.getByText('Muayene Seti 01')).toBeInTheDocument();
      expect(screen.getByText('MUAYENE-01')).toBeInTheDocument();
    });


  });
});

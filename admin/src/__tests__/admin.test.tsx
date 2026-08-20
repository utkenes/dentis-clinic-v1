import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import React from 'react';
import { BrowserRouter } from 'react-router-dom';
import { AuthProvider } from '../lib/auth/AuthContext';
import { Button } from '../components/ui/Button';
import { Badge } from '../components/ui/Badge';
import { Table, Column } from '../components/ui/Table';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';

const createWrapper = () => {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return ({ children }: { children: React.ReactNode }) => (
    <QueryClientProvider client={queryClient}>
      <AuthProvider>
        <BrowserRouter>{children}</BrowserRouter>
      </AuthProvider>
    </QueryClientProvider>
  );
};

describe('Admin Panel Core UI Components', () => {
  it('renders Button component correctly', () => {
    render(<Button>Test Buton</Button>, { wrapper: createWrapper() });
    expect(screen.getByText('Test Buton')).toBeInTheDocument();
  });

  it('renders Badge component with status text', () => {
    render(<Badge variant="success">Aktif Kadro</Badge>, { wrapper: createWrapper() });
    expect(screen.getByText('Aktif Kadro')).toBeInTheDocument();
  });

  it('renders Table component empty state', () => {
    const columns: Column<{ id: number; name: string }>[] = [
      { key: 'name', header: 'Doktor Adı' },
    ];
    render(
      <Table
        columns={columns}
        data={[]}
        keyExtractor={(item) => item.id}
        emptyMessage="Kayıt bulunamadı."
      />,
      { wrapper: createWrapper() }
    );
    expect(screen.getByText('Kayıt bulunamadı.')).toBeInTheDocument();
  });
});

import { describe, it, expect, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { DoctorPatientsPage } from '../features/doctor/DoctorPatientsPage';

vi.mock('../lib/api/doctorPatientsApi', () => ({
  doctorPatientsApi: {
    getDoctorPatients: vi.fn().mockResolvedValue({
      items: [
        {
          id: 1,
          first_name: 'Ahmet',
          last_name: 'Yılmaz',
          phone: '05551112233',
          email: 'patient@baldental.com',
          date_of_birth: '1988-04-12',
          last_appointment: '2026-08-20T10:00:00Z',
          next_appointment: '2026-08-30T10:00:00Z',
          latest_procedure: 'Kompozit Dolgu',
          has_intake_warning: true,
          intake_status: 'COMPLETED',
          document_count: 2,
        },
      ],
      total: 1,
      page: 1,
      page_size: 15,
    }),
  },
}));

describe('DoctorPatientsPage', () => {
  it('renders patient list with search bar and medical risk warning badge', async () => {
    render(
      <MemoryRouter>
        <DoctorPatientsPage />
      </MemoryRouter>
    );

    expect(screen.getByText('Hastalarım')).toBeInTheDocument();
    expect(
      screen.getByPlaceholderText('Hasta adı, soyadı, telefon veya e-posta ile ara...')
    ).toBeInTheDocument();

    const patientName = await screen.findByText('Ahmet Yılmaz');
    expect(patientName).toBeInTheDocument();
    expect(screen.getByText('Medikal Risk')).toBeInTheDocument();
    expect(screen.getByText('Hastayı İncele')).toBeInTheDocument();
  });
});

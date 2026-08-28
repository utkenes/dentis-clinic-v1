import { describe, it, expect } from 'vitest';
import { IntakeStatus, DocumentType, ConsentType, ConsentStatus } from '../types';

describe('Phase 13 Frontend Enums & Components', () => {
  it('correctly exports Phase 13 Enums', () => {
    expect(IntakeStatus.COMPLETED).toBe('COMPLETED');
    expect(DocumentType.PANORAMIC_XRAY).toBe('PANORAMIC_XRAY');
    expect(ConsentType.EXTRACTION_CONSENT).toBe('EXTRACTION_CONSENT');
    expect(ConsentStatus.ACCEPTED).toBe('ACCEPTED');
  });
});

export enum CommunicationChannel {
  IN_APP = 'IN_APP',
  EMAIL = 'EMAIL',
  SMS = 'SMS',
}

export enum CommunicationMessageStatus {
  QUEUED = 'QUEUED',
  PROCESSING = 'PROCESSING',
  SENT = 'SENT',
  FAILED = 'FAILED',
  CANCELLED = 'CANCELLED',
  SKIPPED = 'SKIPPED',
}

export enum AutomationEventType {
  APPOINTMENT_REMINDER_24H = 'APPOINTMENT_REMINDER_24H',
  APPOINTMENT_REMINDER_2H = 'APPOINTMENT_REMINDER_2H',
  RECALL_REMINDER = 'RECALL_REMINDER',
  POST_TREATMENT_FOLLOWUP = 'POST_TREATMENT_FOLLOWUP',
  MANUAL_MESSAGE = 'MANUAL_MESSAGE',
}

export interface CommunicationTemplate {
  id: number;
  clinic_id?: number | null;
  code: string;
  channel: CommunicationChannel;
  event_type: string;
  name: string;
  subject?: string | null;
  body: string;
  is_active: boolean;
  is_system: boolean;

  created_at: string;
  updated_at: string;
}

export interface CommunicationAutomationRule {
  id: number;
  clinic_id: number;
  event_type: AutomationEventType;
  channel: CommunicationChannel;
  template_id: number;
  offset_minutes: number;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface CommunicationAttempt {
  id: number;
  message_id: number;
  attempt_number: number;
  provider: string;
  started_at: string;
  completed_at?: string | null;
  status: string;
  provider_message_id?: string | null;
  error_code?: string | null;
  error_message_safe?: string | null;
}

export interface CommunicationMessage {
  id: number;
  clinic_id: number;
  patient_id: number;
  appointment_id?: number | null;
  recall_id?: number | null;
  channel: CommunicationChannel;
  event_key?: string | null;
  recipient_masked?: string | null;
  subject?: string | null;
  body_snapshot: string;
  status: CommunicationMessageStatus;
  scheduled_for: string;
  sent_at?: string | null;
  failed_at?: string | null;
  processing_started_at?: string | null;
  quota_consumed: boolean;
  failure_reason?: string | null;
  created_at: string;
  attempts?: CommunicationAttempt[];
}

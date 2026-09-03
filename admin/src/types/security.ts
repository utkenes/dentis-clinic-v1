export interface LockedUser {
  id: number;
  email: string;
  role: string;
  failed_login_count: number;
  locked_until: string | null;
  last_failed_login_at: string | null;
}

export interface SecurityEvent {
  id: number;
  action: string;
  actor_id: number | null;
  created_at: string;
}

export interface ClinicSecuritySummary {
  clinic_id: number;
  total_users: number;
  locked_users_count: number;
  locked_users: LockedUser[];
  recent_security_events: SecurityEvent[];
}

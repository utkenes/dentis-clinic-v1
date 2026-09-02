export enum SubscriptionStatus {
  TRIAL = 'TRIAL',
  ACTIVE = 'ACTIVE',
  PAST_DUE = 'PAST_DUE',
  SUSPENDED = 'SUSPENDED',
  CANCELLED = 'CANCELLED',
}

export enum OnboardingStatus {
  NOT_STARTED = 'NOT_STARTED',
  IN_PROGRESS = 'IN_PROGRESS',
  COMPLETED = 'COMPLETED',
}

export interface PlanFeature {
  feature_key: string;
  is_enabled: boolean;
}


export interface PlanLimit {
  limit_key: string;
  limit_value: number;
}

export interface SubscriptionPlan {
  id: number;
  code: string;
  name: string;
  description?: string | null;
  monthly_price: number;
  yearly_price?: number | null;
  currency: string;
  is_active: boolean;
  features: PlanFeature[];
  limits: PlanLimit[];
}

export interface QuotaUsageItem {
  limit_value: number;
  current_value: number;
  usage_percentage: number;
}

export interface EntitlementsOverview {
  subscription_id: number;
  clinic_id: number;
  plan_code: string;
  plan_name: string;
  status: SubscriptionStatus;
  billing_cycle: string;
  current_period_start: string;
  current_period_end: string;
  features: Record<string, boolean>;
  quotas: Record<string, QuotaUsageItem>;
}

export interface OnboardingStatusResponse {
  clinic_id: number;
  onboarding_status: OnboardingStatus;
  onboarding_step: number;
  onboarding_completed_at?: string | null;
  is_completed: boolean;
}

export interface StaffInvitation {
  id: number;
  clinic_id: number;
  email: string;
  role: string;
  expires_at: string;
  invite_url: string;
  created_at: string;
}

export interface PlatformMetric {
  total_clinics: number;
  trial_clinics: number;
  active_clinics: number;
  suspended_clinics: number;
  cancelled_clinics: number;
  total_active_users: number;
  total_appointments: number;
  plan_distribution: Record<string, number>;
}

export interface PlatformClinicItem {
  id: number;
  name: string;
  slug: string;
  email?: string | null;
  phone?: string | null;
  subscription_status: SubscriptionStatus;
  plan_code: string;
  user_count: number;
  onboarding_status: OnboardingStatus;
  created_at: string;
}

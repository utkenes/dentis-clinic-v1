from datetime import datetime
from typing import Dict, Any, List, Optional
from pydantic import BaseModel, EmailStr, Field


class PlanFeatureSchema(BaseModel):
    feature_key: str
    is_enabled: bool


class PlanLimitSchema(BaseModel):
    limit_key: str
    limit_value: int


class SubscriptionPlanResponse(BaseModel):
    id: int
    code: str
    name: str
    description: Optional[str] = None
    monthly_price: float
    yearly_price: Optional[float] = None
    currency: str
    is_active: bool
    features: List[PlanFeatureSchema] = []
    limits: List[PlanLimitSchema] = []

    class Config:
        from_attributes = True


class QuotaUsageItem(BaseModel):
    limit_value: int
    current_value: int
    usage_percentage: int


class EntitlementsOverviewResponse(BaseModel):
    subscription_id: int
    clinic_id: int
    plan_code: str
    plan_name: str
    status: str
    billing_cycle: str
    current_period_start: str
    current_period_end: str
    features: Dict[str, bool]
    quotas: Dict[str, QuotaUsageItem]


class ChangePlanRequest(BaseModel):
    target_plan_code: str
    billing_cycle: str = "MONTHLY"


class CancelSubscriptionRequest(BaseModel):
    cancellation_reason: Optional[str] = None


class OnboardingStatusResponse(BaseModel):
    clinic_id: int
    onboarding_status: str
    onboarding_step: int
    onboarding_completed_at: Optional[str] = None
    is_completed: bool


class OnboardingStepUpdateRequest(BaseModel):
    step_number: int = Field(..., ge=1, le=8)
    step_data: Optional[Dict[str, Any]] = None


class StaffInviteRequest(BaseModel):
    email: EmailStr
    role: str = Field(..., description="STAFF or DOCTOR")


class StaffInviteResponse(BaseModel):
    id: int
    clinic_id: int
    email: str
    role: str
    expires_at: str
    invite_url: str
    created_at: str


class AcceptInviteRequest(BaseModel):
    token: str
    first_name: str
    last_name: str
    password: str = Field(..., min_length=6)


class PlatformClinicItem(BaseModel):
    id: int
    name: str
    slug: str
    email: Optional[str] = None
    phone: Optional[str] = None
    subscription_status: str
    plan_code: str
    user_count: int
    onboarding_status: str
    created_at: str


class PlatformClinicsListResponse(BaseModel):
    items: List[PlatformClinicItem]
    total: int
    page: int
    page_size: int


class PlatformStatusUpdateRequest(BaseModel):
    new_status: str = Field(..., description="SUSPENDED or ACTIVE")
    reason: Optional[str] = None


class PlatformMetricsResponse(BaseModel):
    total_clinics: int
    trial_clinics: int
    active_clinics: int
    suspended_clinics: int
    cancelled_clinics: int
    total_active_users: int
    total_appointments: int
    plan_distribution: Dict[str, int]

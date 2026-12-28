"""Pydantic models for Cashfree membership orders, attempts, and webhook status."""

from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field

PaidPlanSlug = Literal["personal", "business"]
BillingCycle = Literal["monthly", "yearly"]
GatewayEnvironment = Literal["SANDBOX", "PRODUCTION"]
PaymentStatus = Literal["PENDING", "COMPLETED", "FAILED", "EXPIRED", "CANCELLED"]
FulfillmentStatus = Literal["PENDING", "PROCESSING", "COMPLETED", "FAILED", "NEEDS_REVIEW"]
ProviderCreateStatus = Literal["PENDING", "CREATED", "UNKNOWN", "FAILED"]


class CreatePaymentOrderRequest(BaseModel):
    plan_slug: PaidPlanSlug
    billing_cycle: BillingCycle
    client_request_id: str = Field(..., min_length=8, max_length=80)
    customer_phone: str | None = Field(default=None, max_length=24)
    save_phone_to_profile: bool = False


class PaymentOrderSummary(BaseModel):
    order_id: str
    support_reference: str
    plan_slug: PaidPlanSlug
    plan_name: str
    billing_cycle: BillingCycle
    duration_days: int
    amount_paise: int
    amount_rupees: str
    currency: str = "INR"
    gateway: str = "CASHFREE"
    gateway_environment: GatewayEnvironment
    mode: Literal["sandbox", "production"]
    payment_status: PaymentStatus
    fulfillment_status: FulfillmentStatus
    provider_create_status: ProviderCreateStatus = "PENDING"
    open_checkout: bool
    payment_session_id: str | None = None
    resumed: bool = False
    review_reason: str = ""
    failure_reason: str = ""
    applied_at: datetime | None = None
    membership_expires_at_before: datetime | None = None
    membership_expires_at_after: datetime | None = None
    order_expires_at: datetime | None = None
    attempt_count: int = 0
    latest_attempt_status: str = ""
    created_at: datetime
    updated_at: datetime


class MyMembershipResponse(BaseModel):
    plan: Literal["free", "personal", "business"]
    membership_status: Literal["free", "personal", "business", "expired"]
    membership_expires_at: datetime | None = None
    checkout_enabled: bool = False
    cashfree_configured: bool = False
    mode: Literal["sandbox", "production"] = "sandbox"
    open_order: PaymentOrderSummary | None = None


class AdminPaymentOrderItem(BaseModel):
    order_id: str
    support_reference: str
    user_id: str
    plan_slug: PaidPlanSlug
    plan_name: str
    billing_cycle: BillingCycle
    duration_days: int
    amount_paise: int
    amount_rupees: str
    currency: str = "INR"
    gateway_environment: GatewayEnvironment
    payment_status: PaymentStatus
    fulfillment_status: FulfillmentStatus
    open_checkout: bool
    cf_order_id: str = ""
    cf_payment_id: str = ""
    review_reason: str = ""
    failure_reason: str = ""
    attempt_count: int = 0
    applied_at: datetime | None = None
    membership_expires_at_after: datetime | None = None
    created_at: datetime
    updated_at: datetime

"""Admin dashboard, user membership, plan, and coupon management models."""

from datetime import date, datetime
import re
from typing import Literal
from pydantic import BaseModel, Field, model_validator

AccountType = Literal["personal", "business"]
PlanSlug = Literal["free", "personal", "business"]
MembershipStatus = Literal["free", "personal", "business", "expired"]
DurationType = Literal["monthly", "yearly", "custom"]
CouponType = Literal["free_access", "percent_discount", "flat_discount"]
CouponTargetPlan = Literal["personal", "business", "any"]
CouponStatus = Literal["active", "used", "disabled", "expired"]


class AdminOverviewResponse(BaseModel):
    total_users: int
    business_users: int
    premium_users: int
    free_users: int
    expired_users: int
    average_rating: float
    rating_count: int
    new_users_last_7_days: int
    last_updated_at: datetime


class AdminUserItem(BaseModel):
    id: str
    full_name: str
    username: str
    email: str
    mobile: str = ""
    role: Literal["admin", "staff", "user"]
    account_type: AccountType = "personal"
    plan: PlanSlug = "free"
    membership_status: MembershipStatus = "free"
    membership_expires_at: datetime | None = None
    created_at: datetime


class AdminUserListResponse(BaseModel):
    items: list[AdminUserItem]
    total: int
    page: int
    limit: int
    total_pages: int


class GrantMembershipRequest(BaseModel):
    plan: Literal["personal", "business"]
    duration_type: DurationType
    custom_days: int | None = None

    @model_validator(mode="after")
    def validate_duration(self):
        if self.duration_type == "custom":
            if self.custom_days is None or self.custom_days < 1 or self.custom_days > 3650:
                raise ValueError("Custom membership duration must be a whole number from 1 to 3650 days.")
        return self


class PlanItem(BaseModel):
    id: str
    slug: PlanSlug
    name: str
    monthly_price: float
    yearly_price: float
    free_kundli_limit: int = 0
    per_kundli_price: float = 0.0
    kundlis_per_day: int = 0
    kundlis_per_month: int = 0
    kundlis_per_year: int = 0
    is_unlimited: bool = False
    updated_at: datetime | None = None


class UpdatePlanRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=80)
    monthly_price: float = Field(default=0.0, ge=0)
    yearly_price: float = Field(default=0.0, ge=0)
    free_kundli_limit: int | None = Field(default=None, ge=0)
    per_kundli_price: float | None = Field(default=None, ge=0)
    kundlis_per_day: int | None = Field(default=None, ge=0)
    kundlis_per_month: int | None = Field(default=None, ge=0)
    kundlis_per_year: int | None = Field(default=None, ge=0)
    is_unlimited: bool | None = None


class CouponRedemptionItem(BaseModel):
    user_id: str = ""
    user_name: str = ""
    user_email: str = ""
    plan_slug: str = ""
    original_amount: float = 0.0
    discount_amount: float = 0.0
    final_amount: float = 0.0
    redeemed_at: datetime | None = None


class CouponItem(BaseModel):
    id: str
    code: str
    coupon_type: CouponType
    target_plan: CouponTargetPlan
    free_access_days: int | None = None
    discount_value: float | None = None
    max_redemptions: int | None = None
    redemption_count: int = 0
    redemptions: list[CouponRedemptionItem] = Field(default_factory=list)
    expires_at: date
    note: str = ""
    is_active: bool = True
    status: CouponStatus
    created_at: datetime
    updated_at: datetime


class CreateCouponRequest(BaseModel):
    code: str = Field(default="", max_length=20)
    coupon_type: CouponType
    target_plan: CouponTargetPlan
    free_access_days: int | None = None
    discount_value: float | None = None
    max_redemptions: int | None = None
    expires_at: date
    note: str = Field(default="", max_length=300)

    @model_validator(mode="after")
    def validate_coupon(self):
        cleaned_code = self.code.strip().upper()
        if cleaned_code:
            if not re.fullmatch(r"[A-Z0-9]{4,20}", cleaned_code):
                raise ValueError("Coupon code must be 4–20 letters or numbers only.")
        self.code = cleaned_code

        if self.coupon_type == "free_access":
            if self.target_plan not in ("personal", "business"):
                raise ValueError("Free-access coupons must apply to either a Basic or Premium plan.")
            if self.free_access_days is None or self.free_access_days < 1 or self.free_access_days > 3650:
                raise ValueError("Free-access duration must be a whole number from 1 to 3650 days.")
            self.discount_value = None
        elif self.coupon_type == "percent_discount":
            if self.discount_value is None or self.discount_value < 1 or self.discount_value > 100:
                raise ValueError("Percent discount must be between 1 and 100.")
            self.free_access_days = None
        elif self.coupon_type == "flat_discount":
            if self.discount_value is None or self.discount_value <= 0:
                raise ValueError("Flat discount must be greater than zero.")
            self.free_access_days = None

        if self.max_redemptions is not None and self.max_redemptions < 1:
            raise ValueError("Maximum redemptions must be a positive whole number.")

        if self.expires_at < datetime.now().date():
            raise ValueError("Expiry date cannot be in the past.")

        self.note = self.note.strip()
        return self


class UpdateCouponStatusRequest(BaseModel):
    is_active: bool

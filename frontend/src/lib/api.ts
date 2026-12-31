import type {
  AccountType,
  AdminOverview,
  AdminPaymentOrderItem,
  AdminUserItem,
  AdminUserListResponse,
  AuthSessionResponse,
  BillingCycle,
  BirthLocationInput,
  BirthTimeStatus,
  BrandingScope,
  CouponItem,
  CouponStatus,
  CouponTargetPlan,
  CouponType,
  CouponValidateResponse,
  FulfillmentStatus,
  GenderOption,
  GenerateKundliResponse,
  LocationSearchResponse,
  MembershipDurationType,
  MyMembershipResponse,
  OrganizationSettings,
  PaidPlanSlug,
  PaymentOrderSummary,
  PaymentStatus,
  PlanItem,
  PublicBranding,
  ReportLanguage,
  SavedKundliListResponse,
  SavedKundliSummary,
  ServerCapabilities,
  UserPublic,
} from "@/types";

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(path, {
    ...init,
    credentials: "include",
    headers: {
      ...(init?.body instanceof FormData ? {} : { "Content-Type": "application/json" }),
      ...(init?.headers || {}),
    },
  });

  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const json = await res.json();
      if (typeof json?.detail === "string") {
        detail = json.detail;
      } else if (Array.isArray(json?.detail) && json.detail[0]?.msg) {
        detail = json.detail.map((d: { msg: string }) => d.msg).join("; ");
      }
    } catch {
      // ignore non-JSON body
    }
    throw new ApiError(detail, res.status);
  }

  return (await res.json()) as T;
}

export const api = {
  getPublicBranding: () => request<PublicBranding>("/api/settings/public", { cache: "no-store" }),
  login: (identifier: string, password: string) =>
    request<AuthSessionResponse>("/api/auth/login", {
      method: "POST",
      body: JSON.stringify({ identifier, password }),
    }),
  register: (full_name: string, email: string, password: string, mobile?: string) =>
    request<AuthSessionResponse>("/api/auth/register", {
      method: "POST",
      body: JSON.stringify({ full_name, email, password, mobile: mobile || "" }),
    }),
  logout: () => request<{ message: string }>("/api/auth/logout", { method: "POST" }),
  me: () => request<AuthSessionResponse>("/api/auth/me", { cache: "no-store" }),
  updateProfile: (payload: {
    account_type: AccountType;
    full_name: string;
    mobile: string;
    address: string;
    organization_name: string;
    head_name: string;
  }) =>
    request<UserPublic>("/api/auth/profile", {
      method: "PUT",
      body: JSON.stringify(payload),
    }),

  getSettings: () => request<OrganizationSettings>("/api/settings", { cache: "no-store" }),
  listPublicPlans: () => request<PlanItem[]>("/api/settings/plans/public", { cache: "no-store" }),
  listPlans: () => request<PlanItem[]>("/api/settings/plans", { cache: "no-store" }),
  getMyMembership: () => request<MyMembershipResponse>("/api/payments/my-membership", { cache: "no-store" }),
  validateCoupon: (payload: {
    code: string;
    plan_slug: PaidPlanSlug;
    billing_cycle: BillingCycle;
  }) =>
    request<CouponValidateResponse>("/api/payments/coupons/validate", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  createPaymentOrder: (payload: {
    plan_slug: PaidPlanSlug;
    billing_cycle: BillingCycle;
    client_request_id: string;
    customer_phone?: string;
    save_phone_to_profile?: boolean;
    coupon_code?: string;
  }) =>
    request<PaymentOrderSummary>("/api/payments/orders", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  getPaymentOrder: (orderId: string) =>
    request<PaymentOrderSummary>(`/api/payments/orders/${encodeURIComponent(orderId)}`, {
      cache: "no-store",
    }),
  refreshPaymentOrder: (orderId: string) =>
    request<PaymentOrderSummary>(`/api/payments/orders/${encodeURIComponent(orderId)}/refresh`, {
      method: "POST",
    }),
  cancelPaymentOrder: (orderId: string) =>
    request<PaymentOrderSummary>(`/api/payments/orders/${encodeURIComponent(orderId)}/cancel`, {
      method: "POST",
    }),
  listAdminPaymentOrders: (
    status: "all" | FulfillmentStatus = "all",
    paymentStatus: "all" | PaymentStatus = "all"
  ) => {
    const usp = new URLSearchParams();
    usp.set("fulfillment_status", status);
    usp.set("payment_status", paymentStatus);
    return request<AdminPaymentOrderItem[]>(`/api/admin/payments/orders?${usp.toString()}`, {
      cache: "no-store",
    });
  },
  reconcileAdminPaymentOrder: (orderId: string) =>
    request<AdminPaymentOrderItem>(`/api/admin/payments/orders/${encodeURIComponent(orderId)}/reconcile`, {
      method: "POST",
    }),
  getCapabilities: () => request<ServerCapabilities>("/api/settings/capabilities", { cache: "no-store" }),
  updateSettings: (
    payload: Pick<
      OrganizationSettings,
      | "organization_name"
      | "organization_name_hi"
      | "tagline"
      | "address"
      | "phone"
      | "email"
      | "website"
      | "primary_color"
      | "secondary_color"
      | "accent_color"
      | "logo_shape"
      | "branding_scope"
      | "ai_explanations_enabled"
      | "calculation_conventions"
    >
  ) =>
    request<OrganizationSettings>("/api/settings", {
      method: "PUT",
      body: JSON.stringify(payload),
    }),
  uploadLogo: (file: File, scope: BrandingScope = "site_and_pdf") => {
    const fd = new FormData();
    fd.append("file", file);
    return request<OrganizationSettings>(`/api/settings/logo?scope=${encodeURIComponent(scope)}`, {
      method: "POST",
      body: fd,
    });
  },
  clearLogo: (scope: BrandingScope = "site_and_pdf") =>
    request<OrganizationSettings>(`/api/settings/logo?scope=${encodeURIComponent(scope)}`, {
      method: "DELETE",
    }),

  searchLocations: (query: string, limit = 6) =>
    request<LocationSearchResponse>("/api/locations/search", {
      method: "POST",
      body: JSON.stringify({ query, limit }),
    }),

  generateKundli: (payload: {
    person_name: string;
    gender?: GenderOption | null;
    language: ReportLanguage;
    birth_date: string;
    birth_time: string | null;
    birth_time_status: BirthTimeStatus;
    location: BirthLocationInput;
    reference_number: string;
    notes: string;
  }) =>
    request<GenerateKundliResponse>("/api/kundlis/generate", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  discardTempKundli: (tempId: string) =>
    request<{ message: string }>(`/api/kundlis/temp/${encodeURIComponent(tempId)}`, {
      method: "DELETE",
    }),

  saveKundli: (temp_id: string, saved_name: string) =>
    request<SavedKundliSummary>("/api/kundlis", {
      method: "POST",
      body: JSON.stringify({ temp_id, saved_name }),
    }),

  listKundlis: (params: {
    q?: string;
    sort_by?: string;
    sort_order?: "asc" | "desc";
    limit?: number;
    skip?: number;
  }) => {
    const usp = new URLSearchParams();
    if (params.q) usp.set("q", params.q);
    if (params.sort_by) usp.set("sort_by", params.sort_by);
    if (params.sort_order) usp.set("sort_order", params.sort_order);
    if (params.limit) usp.set("limit", String(params.limit));
    if (params.skip) usp.set("skip", String(params.skip));
    return request<SavedKundliListResponse>(`/api/kundlis?${usp.toString()}`, { cache: "no-store" });
  },

  renameKundli: (id: string, saved_name: string) =>
    request<SavedKundliSummary>(`/api/kundlis/${encodeURIComponent(id)}`, {
      method: "PATCH",
      body: JSON.stringify({ saved_name }),
    }),

  deleteKundli: (id: string) =>
    request<{ message: string }>(`/api/kundlis/${encodeURIComponent(id)}`, {
      method: "DELETE",
    }),

  sendWhatsAppBusiness: (id: string, recipient_phone: string, recipient_consent_confirmed: boolean) =>
    request<{ status: string; method: string; message_id?: string }>(
      `/api/kundlis/${encodeURIComponent(id)}/whatsapp`,
      {
        method: "POST",
        body: JSON.stringify({ recipient_phone, recipient_consent_confirmed }),
      }
    ),

  getAdminOverview: () => request<AdminOverview>("/api/admin/overview", { cache: "no-store" }),

  listAdminUsers: (params: { q?: string; page?: number; limit?: number }) => {
    const usp = new URLSearchParams();
    if (params.q) usp.set("q", params.q);
    if (params.page) usp.set("page", String(params.page));
    if (params.limit) usp.set("limit", String(params.limit));
    return request<AdminUserListResponse>(`/api/admin/users?${usp.toString()}`, { cache: "no-store" });
  },

  grantUserMembership: (
    userId: string,
    payload: { plan: "personal" | "business"; duration_type: MembershipDurationType; custom_days?: number }
  ) =>
    request<AdminUserItem>(`/api/admin/users/${encodeURIComponent(userId)}/grant-membership`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  revokeUserMembership: (userId: string) =>
    request<AdminUserItem>(`/api/admin/users/${encodeURIComponent(userId)}/revoke-membership`, {
      method: "POST",
    }),

  getAdminUserSettings: (userId: string) =>
    request<OrganizationSettings>(`/api/admin/users/${encodeURIComponent(userId)}/settings`, {
      cache: "no-store",
    }),

  updateAdminUserSettings: (
    userId: string,
    payload: Pick<
      OrganizationSettings,
      | "organization_name"
      | "organization_name_hi"
      | "tagline"
      | "address"
      | "phone"
      | "email"
      | "website"
      | "primary_color"
      | "secondary_color"
      | "accent_color"
      | "logo_shape"
      | "branding_scope"
      | "ai_explanations_enabled"
      | "calculation_conventions"
    >
  ) =>
    request<OrganizationSettings>(`/api/admin/users/${encodeURIComponent(userId)}/settings`, {
      method: "PUT",
      body: JSON.stringify(payload),
    }),

  listAdminPlans: () => request<PlanItem[]>("/api/admin/plans", { cache: "no-store" }),

  updateAdminPlan: (
    planId: string,
    payload: {
      name: string;
      monthly_price: number;
      yearly_price: number;
      free_kundli_limit?: number;
      per_kundli_price?: number;
      kundlis_per_day?: number;
      kundlis_per_month?: number;
      kundlis_per_year?: number;
      is_unlimited?: boolean;
    }
  ) =>
    request<PlanItem>(`/api/admin/plans/${encodeURIComponent(planId)}`, {
      method: "PUT",
      body: JSON.stringify(payload),
    }),

  listAdminCoupons: (params: { status?: "all" | CouponStatus; q?: string }) => {
    const usp = new URLSearchParams();
    if (params.status) usp.set("status", params.status);
    if (params.q) usp.set("q", params.q);
    return request<CouponItem[]>(`/api/admin/coupons?${usp.toString()}`, { cache: "no-store" });
  },

  createAdminCoupon: (payload: {
    code?: string;
    coupon_type: CouponType;
    target_plan: CouponTargetPlan;
    free_access_days?: number | null;
    discount_value?: number | null;
    max_redemptions?: number | null;
    expires_at: string;
    note?: string;
  }) =>
    request<CouponItem>("/api/admin/coupons", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  updateAdminCouponStatus: (couponId: string, is_active: boolean) =>
    request<CouponItem>(`/api/admin/coupons/${encodeURIComponent(couponId)}/status`, {
      method: "PATCH",
      body: JSON.stringify({ is_active }),
    }),

  deleteAdminCoupon: (couponId: string) =>
    request<{ message: string }>(`/api/admin/coupons/${encodeURIComponent(couponId)}`, {
      method: "DELETE",
    }),
};

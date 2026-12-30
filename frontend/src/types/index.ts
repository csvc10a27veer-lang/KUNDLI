export interface UserPublic {
  id: string;
  username: string;
  email: string;
  full_name: string;
  role: "admin" | "staff" | "user";
  is_active: boolean;
  account_type?: AccountType;
  mobile?: string;
  address?: string;
  organization_name?: string;
  head_name?: string;
  last_login_at?: string | null;
  created_at: string;
}

export interface AuthSessionResponse {
  user: UserPublic;
  session_expires_at: string;
  session_timeout_minutes: number;
}

export type LogoShape = "circle" | "square";

export interface PublicBranding {
  organization_name: string;
  organization_name_hi?: string;
  tagline: string;
  primary_color: string;
  secondary_color: string;
  accent_color: string;
  has_logo: boolean;
  logo_shape?: LogoShape;
  updated_at?: string | null;
}

export interface CalculationConventions {
  zodiac_type: "sidereal";
  ayanamsha: "lahiri" | "true_citra" | "raman" | "kp" | "yukteshwar";
  house_system: "whole_sign" | "equal_lagna" | "bhava_chalit_sripati" | "placidus";
  lunar_node: "mean" | "true";
  nakshatra_pada_method: "standard_13deg20_pada_3deg20";
  dasha_system: "vimshottari";
  dasha_year_days: "365.2425" | "365.25" | "360";
  chart_style: "north_indian" | "south_indian";
  divisional_charts: Array<"D1" | "D9" | "D10">;
  report_sections: Array<
    "birth_details" | "lagna_chart" | "navamsa_chart" | "planetary_positions" | "vimshottari_dasha" | "notes"
  >;
  reviewer_confirmed: boolean;
  reviewer_name: string;
  reviewer_notes: string;
  confirmed_at?: string | null;
}

export type BrandingScope = "site_and_pdf" | "pdf_only";

export interface OrganizationSettings extends PublicBranding {
  address: string;
  phone: string;
  email: string;
  website: string;
  logo_shape: LogoShape;
  branding_scope: BrandingScope;
  pdf_organization_name: string;
  pdf_organization_name_hi: string;
  pdf_tagline: string;
  pdf_address: string;
  pdf_phone: string;
  pdf_email: string;
  pdf_has_logo: boolean;
  pdf_logo_shape: LogoShape;
  pdf_logo_cleared: boolean;
  ai_explanations_enabled: boolean;
  calculation_conventions: CalculationConventions;
  updated_at?: string | null;
}

export interface ServerCapabilities {
  ephemeris_provider: string;
  geocoding_provider: string;
  whatsapp_business_api_configured: boolean;
}

export interface LocationCandidate {
  display_name: string;
  city: string;
  state: string;
  country: string;
  latitude: number;
  longitude: number;
  timezone: string;
  source: string;
}

export interface LocationSearchResponse {
  query: string;
  results: LocationCandidate[];
  warnings: string[];
}

export interface BirthLocationInput {
  display_name: string;
  city: string;
  state: string;
  country: string;
  latitude: number;
  longitude: number;
  timezone: string;
}

export type BirthTimeStatus = "exact" | "approximate" | "unknown";
export type GenderOption = "male" | "female" | "other";
export type ReportLanguage =
  | "en"
  | "hi"
  | "mr"
  | "gu"
  | "bn"
  | "ta"
  | "te"
  | "kn"
  | "ml"
  | "pa"
  | "or"
  | "sa";

export interface PlanetPosition {
  name: string;
  longitude: number;
  sign: string;
  sign_num: number;
  degree_in_sign: number;
  degree_dms: string;
  house: number;
  nakshatra: string;
  pada: number;
  retrograde: boolean;
  is_combust: boolean;
}

export interface DashaPeriod {
  lord: string;
  start_date: string;
  end_date: string;
  duration_years: number;
}

export interface ChartData {
  ascendant_sign: string;
  ascendant_sign_num: number;
  ascendant_degree: number;
  ascendant_degree_dms: string;
  ascendant_nakshatra: string;
  ascendant_pada: number;
  moon_sign: string;
  moon_nakshatra: string;
  moon_pada: number;
  sun_sign: string;
  planets: PlanetPosition[];
  d1_houses: Record<string, string[]>;
  d9_houses: Record<string, string[]>;
  d9_ascendant_sign_num: number;
  vimshottari_dasha: DashaPeriod[];
  dasha_balance_note: string;
}

export interface CalculationMetadata {
  source: string;
  version: string;
  conventions: CalculationConventions;
  calculated_at_utc: string;
  local_datetime_iso: string;
  utc_datetime_iso: string;
  timezone: string;
  utc_offset: string;
  julian_day_ut: number;
  ayanamsha_value_deg: number;
  time_reliability_warning?: string | null;
}

export interface GenerateKundliResponse {
  temp_id: string;
  suggested_saved_name: string;
  suggested_filename: string;
  person_name: string;
  gender?: GenderOption | null;
  language?: ReportLanguage;
  birth_date: string;
  birth_time: string | null;
  birth_time_status: BirthTimeStatus;
  location: BirthLocationInput;
  reference_number: string;
  notes: string;
  warnings: string[];
  calculation_meta: CalculationMetadata;
  chart_data: ChartData;
  expires_at: string;
}

export interface SavedKundliSummary {
  id: string;
  saved_name: string;
  filename: string;
  person_name: string;
  gender?: GenderOption | null;
  language?: ReportLanguage;
  birth_date: string;
  birth_time: string | null;
  birth_time_status: BirthTimeStatus;
  location_display: string;
  reference_number: string;
  created_by: {
    user_id: string;
    username: string;
    full_name: string;
  };
  created_at: string;
  updated_at: string;
}

export interface SavedKundliListResponse {
  items: SavedKundliSummary[];
  total: number;
}

export type AccountType = "personal" | "business";
export type PlanSlug = "free" | "personal" | "business";
export type MembershipStatus = "free" | "personal" | "business" | "expired";
export type MembershipDurationType = "monthly" | "yearly" | "custom";
export type CouponType = "free_access" | "percent_discount" | "flat_discount";
export type CouponTargetPlan = "personal" | "business" | "any";
export type CouponStatus = "active" | "used" | "disabled" | "expired";

export interface AdminOverview {
  total_users: number;
  business_users: number;
  premium_users: number;
  free_users: number;
  expired_users: number;
  average_rating: number;
  rating_count: number;
  new_users_last_7_days: number;
  last_updated_at: string;
}

export interface AdminUserItem {
  id: string;
  full_name: string;
  username: string;
  email: string;
  mobile: string;
  role: "admin" | "staff" | "user";
  account_type: AccountType;
  plan: PlanSlug;
  membership_status: MembershipStatus;
  membership_expires_at: string | null;
  created_at: string;
}

export interface AdminUserListResponse {
  items: AdminUserItem[];
  total: number;
  page: number;
  limit: number;
  total_pages: number;
}

export interface PlanItem {
  id: string;
  slug: PlanSlug;
  name: string;
  monthly_price: number;
  yearly_price: number;
  free_kundli_limit: number;
  per_kundli_price: number;
  kundlis_per_day: number;
  kundlis_per_month: number;
  kundlis_per_year: number;
  is_unlimited?: boolean;
  updated_at?: string | null;
}

export interface CouponRedemptionItem {
  user_id: string;
  user_name: string;
  user_email: string;
  plan_slug: string;
  original_amount: number;
  discount_amount: number;
  final_amount: number;
  redeemed_at?: string | null;
}

export interface CouponItem {
  id: string;
  code: string;
  coupon_type: CouponType;
  target_plan: CouponTargetPlan;
  free_access_days: number | null;
  discount_value: number | null;
  max_redemptions: number | null;
  redemption_count: number;
  redemptions?: CouponRedemptionItem[];
  expires_at: string;
  note: string;
  is_active: boolean;
  status: CouponStatus;
  created_at: string;
  updated_at: string;
}

export type PaidPlanSlug = "personal" | "business";
export type BillingCycle = "monthly" | "yearly";
export type GatewayEnvironment = "SANDBOX" | "PRODUCTION";
export type PaymentStatus = "PENDING" | "COMPLETED" | "FAILED" | "EXPIRED" | "CANCELLED";
export type FulfillmentStatus = "PENDING" | "PROCESSING" | "COMPLETED" | "FAILED" | "NEEDS_REVIEW";
export type ProviderCreateStatus = "PENDING" | "CREATED" | "UNKNOWN" | "FAILED";

export interface PaymentOrderSummary {
  order_id: string;
  support_reference: string;
  plan_slug: PaidPlanSlug;
  plan_name: string;
  billing_cycle: BillingCycle;
  duration_days: number;
  amount_paise: number;
  amount_rupees: string;
  currency: string;
  gateway: string;
  gateway_environment: GatewayEnvironment;
  mode: "sandbox" | "production";
  payment_status: PaymentStatus;
  fulfillment_status: FulfillmentStatus;
  provider_create_status: ProviderCreateStatus;
  open_checkout: boolean;
  payment_session_id: string | null;
  resumed: boolean;
  review_reason: string;
  failure_reason: string;
  applied_at: string | null;
  membership_expires_at_before: string | null;
  membership_expires_at_after: string | null;
  order_expires_at: string | null;
  attempt_count: number;
  latest_attempt_status: string;
  created_at: string;
  updated_at: string;
}

export interface MyMembershipResponse {
  plan: PlanSlug;
  membership_status: MembershipStatus;
  membership_expires_at: string | null;
  checkout_enabled: boolean;
  cashfree_configured: boolean;
  mode: "sandbox" | "production";
  open_order: PaymentOrderSummary | null;
}

export interface CouponValidateResponse {
  code: string;
  coupon_type: CouponType;
  target_plan: CouponTargetPlan;
  plan_slug: PaidPlanSlug;
  plan_name: string;
  billing_cycle: BillingCycle;
  duration_days: number;
  original_amount_paise: number;
  discount_amount_paise: number;
  final_amount_paise: number;
  original_amount_rupees: string;
  discount_amount_rupees: string;
  final_amount_rupees: string;
  is_free_checkout: boolean;
  free_access_days: number | null;
}

export interface AdminPaymentOrderItem {
  order_id: string;
  support_reference: string;
  user_id: string;
  user_name: string;
  user_email: string;
  user_mobile: string;
  plan_slug: PaidPlanSlug;
  plan_name: string;
  billing_cycle: BillingCycle;
  duration_days: number;
  amount_paise: number;
  amount_rupees: string;
  coupon_code?: string;
  original_amount_paise?: number | null;
  discount_amount_paise?: number;
  currency: string;
  gateway_environment: GatewayEnvironment;
  payment_status: PaymentStatus;
  fulfillment_status: FulfillmentStatus;
  open_checkout: boolean;
  cf_order_id: string;
  cf_payment_id: string;
  review_reason: string;
  failure_reason: string;
  attempt_count: number;
  applied_at: string | null;
  membership_expires_at_before: string | null;
  membership_expires_at_after: string | null;
  created_at: string;
  updated_at: string;
}

export interface UserPublic {
  id: string;
  username: string;
  email: string;
  full_name: string;
  role: "admin" | "staff" | "user";
  is_active: boolean;
  last_login_at?: string | null;
  created_at: string;
}

export interface AuthSessionResponse {
  user: UserPublic;
  session_expires_at: string;
  session_timeout_minutes: number;
}

export interface PublicBranding {
  organization_name: string;
  tagline: string;
  primary_color: string;
  secondary_color: string;
  accent_color: string;
  has_logo: boolean;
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
  branding_scope: BrandingScope;
  pdf_organization_name: string;
  pdf_tagline: string;
  pdf_address: string;
  pdf_phone: string;
  pdf_email: string;
  pdf_has_logo: boolean;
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

"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import {
  BookMarked,
  Building2,
  CheckCircle2,
  CreditCard,
  LayoutDashboard,
  LogOut,
  Mail,
  MapPin,
  Menu,
  Phone,
  Settings as SettingsIcon,
  User,
  X,
} from "lucide-react";
import { api, ApiError } from "@/lib/api";
import type { AccountType, OrganizationSettings, UserPublic } from "@/types";

type FooterDocKey = "privacy" | "terms" | "help";

const FOOTER_DOC_CONTENT: Record<FooterDocKey, { title: string; body: string[] }> = {
  privacy: {
    title: "Privacy Policy",
    body: [
      "Birth dates, times, locations, and generated Kundli PDFs are stored strictly for authorized staff workflows of Vedic Jyotish Sansthan Prayagraj.",
      "Staff sessions are protected via HttpOnly cookies and automatically expire after inactivity. Temporary unsaved previews are purged automatically.",
    ],
  },
  terms: {
    title: "Terms & Conditions",
    body: [
      "This portal is restricted to authorized staff of Vedic Jyotish Sansthan Prayagraj for deterministic Kundli calculation, archival, and client PDF delivery.",
      "Astrological outputs follow the active organization calculation profile configured in Settings.",
    ],
  },
  help: {
    title: "Staff Portal Help",
    body: [
      "1. Enter full name, gender, birth date, birth time (or mark unknown/approximate), and select a birth place from search.",
      "2. Click Generate Kundli to preview the A4 PDF report, then Save Kundli to archive it or share via WhatsApp.",
      "3. Administrators can update organization logo, contact details, and calculation conventions under Settings.",
    ],
  },
};

interface AppShellProps {
  children: (ctx: {
    user: UserPublic;
    orgSettings: OrganizationSettings;
    refreshSettings: () => Promise<void>;
  }) => React.ReactNode;
}

// Module-level cache prevents "Verifying session..." flash on client-side page transitions
let cachedUser: UserPublic | null = null;
let cachedOrgSettings: OrganizationSettings | null = null;
let cachedExpiresAt: Date | null = null;

function clearAppShellCache() {
  cachedUser = null;
  cachedOrgSettings = null;
  cachedExpiresAt = null;
}

export function AppShell({ children }: AppShellProps) {
  const pathname = usePathname();
  const router = useRouter();
  const [user, setUser] = useState<UserPublic | null>(() => cachedUser);
  const [orgSettings, setOrgSettings] = useState<OrganizationSettings | null>(() => cachedOrgSettings);
  const [expiresAt, setExpiresAt] = useState<Date | null>(() => cachedExpiresAt);
  const [loading, setLoading] = useState(() => !(cachedUser && cachedOrgSettings));
  const [activeFooterDoc, setActiveFooterDoc] = useState<FooterDocKey | null>(null);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [signOutConfirmOpen, setSignOutConfirmOpen] = useState(false);
  const [signingOut, setSigningOut] = useState(false);
  const [profileModalOpen, setProfileModalOpen] = useState(false);
  const [profileType, setProfileType] = useState<AccountType>("personal");
  const [profileName, setProfileName] = useState("");
  const [profileMobile, setProfileMobile] = useState("");
  const [profileAddress, setProfileAddress] = useState("");
  const [profileOrgName, setProfileOrgName] = useState("");
  const [profileHeadName, setProfileHeadName] = useState("");
  const [profileSaving, setProfileSaving] = useState(false);
  const [profileError, setProfileError] = useState<string | null>(null);
  const [profileSuccess, setProfileSuccess] = useState<string | null>(null);

  const openProfileModal = () => {
    if (!user) return;
    setProfileType(user.account_type === "business" ? "business" : "personal");
    setProfileName(user.full_name || "");
    setProfileMobile(user.mobile || "");
    setProfileAddress(user.address || "");
    setProfileOrgName(user.organization_name || "");
    setProfileHeadName(user.head_name || user.full_name || "");
    setProfileError(null);
    setProfileSuccess(null);
    setMobileMenuOpen(false);
    setProfileModalOpen(true);
  };

  const handleSaveProfile = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!user) return;
    setProfileError(null);
    setProfileSuccess(null);

    if (profileType === "business") {
      if (profileOrgName.trim().length < 2) {
        setProfileError("Please enter your organization name (at least 2 characters).");
        return;
      }
      if (profileHeadName.trim().length < 2) {
        setProfileError("Please enter the organization head name (at least 2 characters).");
        return;
      }
    } else if (profileName.trim().length < 2) {
      setProfileError("Please enter your name (at least 2 characters).");
      return;
    }

    setProfileSaving(true);
    try {
      const updated = await api.updateProfile({
        account_type: profileType,
        full_name: profileName.trim(),
        mobile: profileMobile.trim(),
        address: profileAddress.trim(),
        organization_name: profileOrgName.trim(),
        head_name: profileHeadName.trim(),
      });
      cachedUser = updated;
      setUser(updated);
      setProfileSuccess("Profile details saved successfully.");
    } catch (err) {
      setProfileError(err instanceof ApiError ? err.message : "Failed to save profile details.");
    } finally {
      setProfileSaving(false);
    }
  };

  const loadSessionAndSettings = async () => {
    try {
      const [me, settings] = await Promise.all([api.me(), api.getSettings()]);
      const nextExp = new Date(me.session_expires_at);
      cachedUser = me.user;
      cachedExpiresAt = nextExp;
      cachedOrgSettings = settings;
      setUser(me.user);
      setExpiresAt(nextExp);
      setOrgSettings(settings);
    } catch (err) {
      clearAppShellCache();
      if (err instanceof ApiError && err.status === 401) {
        router.replace("/login?reason=session_expired");
        return;
      }
      router.replace("/login");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    setMobileMenuOpen(false);
    loadSessionAndSettings();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [pathname]);

  useEffect(() => {
    if (!expiresAt) return;
    const tick = () => {
      const diffMs = expiresAt.getTime() - Date.now();
      if (diffMs <= 0) {
        router.replace("/login?reason=timeout");
      }
    };
    tick();
    const id = setInterval(tick, 15000);
    return () => clearInterval(id);
  }, [expiresAt, router]);

  const handleSignOut = async () => {
    setSigningOut(true);
    try {
      await api.logout();
    } catch {
      // Ignore network errors on sign out
    }
    clearAppShellCache();
    setSignOutConfirmOpen(false);
    setSigningOut(false);
    router.replace("/login");
  };

  if (loading || !user || !orgSettings) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-parchment">
        <div className="rounded-xl border border-stone-200 bg-white px-6 py-4 text-sm text-stone-600 shadow-sm">
          Verifying session...
        </div>
      </div>
    );
  }

  const logoSrc = orgSettings.has_logo
    ? `/api/settings/logo?t=${encodeURIComponent(orgSettings.updated_at || "1")}`
    : "/images/vjsp-logo.png?v=2";
  const footerAddress = orgSettings.address?.trim() || "Prayagraj, Uttar Pradesh, India";
  const footerEmail = orgSettings.email?.trim() || "support@vjsp.org";
  const footerPhone = orgSettings.phone?.trim() || "+91 98765 43210";

  return (
    <div
      className="flex min-h-screen flex-col"
      style={{
        background:
          "radial-gradient(circle at 18% 18%, rgba(244, 197, 66, 0.08) 0%, transparent 45%), radial-gradient(circle at 84% 72%, rgba(217, 119, 6, 0.05) 0%, transparent 48%), linear-gradient(180deg, #FFFFFF 0%, #FDFBF5 55%, #FAF4E6 100%)",
      }}
    >
      <div
        className={`flex min-h-screen flex-col transition duration-200 ${
          profileModalOpen ? "pointer-events-none select-none blur-sm" : ""
        }`}
      >
      <header
        className="sticky top-0 z-30 overflow-hidden border-b-2 border-[#E5B95C]/90 text-white shadow-sm"
        style={{
          background:
            "linear-gradient(90deg, #430A0E 0%, #5F1218 28%, #6D181E 50%, #5F1218 72%, #430A0E 100%)",
        }}
      >
        {/* Ornate golden mandala corner filigree */}
        {/* eslint-disable-next-line @next/next/no-img-element */}
        <img
          src="/images/corner-mandala.png"
          alt=""
          aria-hidden="true"
          className="pointer-events-none absolute left-0 top-0 h-14 w-auto opacity-80 sm:h-16"
        />
        {/* eslint-disable-next-line @next/next/no-img-element */}
        <img
          src="/images/corner-mandala.png"
          alt=""
          aria-hidden="true"
          className="pointer-events-none absolute right-0 top-0 h-14 w-auto -scale-x-100 opacity-80 sm:h-16"
        />

        <div className="relative z-10 mx-auto flex w-full max-w-[1400px] items-center justify-between gap-3 px-4 py-1.5 sm:px-6 sm:py-2 lg:px-8">
          {/* Left: Circular seal logo + organization title */}
          <div className="flex min-w-0 flex-1 items-center gap-4 lg:flex-initial">
            <Link href="/dashboard" className="group flex min-w-0 items-center gap-2.5 sm:gap-3">
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img
                src={logoSrc}
                alt={orgSettings.organization_name}
                className={`h-10 w-10 shrink-0 drop-shadow-[0_2px_6px_rgba(0,0,0,0.45)] transition-transform group-hover:scale-105 sm:h-11 sm:w-11 lg:h-12 lg:w-12 ${
                  orgSettings.logo_shape === "square"
                    ? "rounded-lg bg-white/95 object-cover"
                    : "rounded-full object-contain"
                }`}
              />
              <div className="min-w-0">
                <span className="block truncate text-sm font-semibold tracking-tight text-white sm:text-[15px]">
                  {orgSettings.organization_name}
                </span>
                <span className="block truncate text-[10px] text-amber-200/80 sm:text-[11px]">
                  {orgSettings.tagline || "Kundli Generation & Archive Portal"}
                </span>
              </div>
            </Link>
            <div className="hidden h-6 w-px shrink-0 bg-amber-200/25 xl:block" aria-hidden="true" />
          </div>

          {/* Center: Primary navigation (desktop) */}
          <nav className="hidden shrink-0 items-center gap-1.5 lg:flex" aria-label="Primary navigation">
            <Link
              href="/dashboard"
              className={`inline-flex items-center gap-1.5 whitespace-nowrap rounded-lg px-3 py-1.5 text-sm font-medium transition ${pathname === "/dashboard"
                ? "bg-[#F3D37A] font-semibold text-[#3B0D11] shadow-sm"
                : "text-amber-50/90 hover:bg-white/10 hover:text-white"
                }`}
            >
              <LayoutDashboard className="h-4 w-4 shrink-0" />
              Dashboard
            </Link>
            <Link
              href="/saved"
              className={`inline-flex items-center gap-1.5 whitespace-nowrap rounded-lg px-3 py-1.5 text-sm font-medium transition ${pathname === "/saved"
                ? "bg-[#F3D37A] font-semibold text-[#3B0D11] shadow-sm"
                : "text-amber-50/90 hover:bg-white/10 hover:text-white"
                }`}
            >
              <BookMarked className="h-4 w-4 shrink-0" />
              Saved Kundlis
            </Link>
            <Link
              href="/plans"
              className={`inline-flex items-center gap-1.5 whitespace-nowrap rounded-lg px-3 py-1.5 text-sm font-medium transition ${pathname === "/plans"
                ? "bg-[#F3D37A] font-semibold text-[#3B0D11] shadow-sm"
                : "text-amber-50/90 hover:bg-white/10 hover:text-white"
                }`}
            >
              <CreditCard className="h-4 w-4 shrink-0" />
              Plans
            </Link>
            <Link
              href="/settings"
              title="Organization Branding & Calculation Settings"
              className={`inline-flex items-center gap-1.5 whitespace-nowrap rounded-lg px-3 py-1.5 text-sm font-medium transition ${pathname === "/settings"
                ? "bg-[#F3D37A] font-semibold text-[#3B0D11] shadow-sm"
                : "text-amber-50/90 hover:bg-white/10 hover:text-white"
                }`}
            >
              <SettingsIcon className="h-4 w-4 shrink-0" />
              <span>Settings</span>
            </Link>
          </nav>

          {/* Right: user profile & sign out (desktop) */}
          <div className="hidden shrink-0 items-center gap-3 lg:flex">
            <div className="h-7 w-px bg-amber-200/25" aria-hidden="true" />
            <button
              type="button"
              onClick={openProfileModal}
              title="Edit account & profile details"
              className="flex items-center gap-2.5 rounded-xl px-2 py-1 text-left transition hover:bg-white/10"
            >
              <div className="text-right leading-tight">
                <div className="whitespace-nowrap text-xs font-semibold text-white">
                  {user.account_type === "business" && user.organization_name
                    ? user.organization_name
                    : user.full_name}
                </div>
                <div className="text-[10px] font-medium uppercase tracking-wider text-[#F3D37A]">
                  {user.account_type === "business"
                    ? "Organization"
                    : user.role === "user"
                      ? "Personal"
                      : user.role}
                </div>
              </div>
              <div
                className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-[#F3D37A] text-[#3B0D11] shadow-sm"
                aria-hidden="true"
              >
                <User className="h-4 w-4" />
              </div>
            </button>
            <button
              type="button"
              onClick={() => setSignOutConfirmOpen(true)}
              className="inline-flex items-center gap-1.5 whitespace-nowrap rounded-lg border border-amber-200/40 bg-white/5 px-3 py-1.5 text-xs font-medium text-amber-50 transition hover:border-amber-200/75 hover:bg-white/15"
            >
              <LogOut className="h-3.5 w-3.5 shrink-0 text-[#F3D37A]" />
              Sign Out
            </button>
          </div>

          {/* Mobile / tablet: three-line menu toggle */}
          <button
            type="button"
            onClick={() => setMobileMenuOpen((prev) => !prev)}
            aria-label={mobileMenuOpen ? "Close navigation menu" : "Open navigation menu"}
            aria-expanded={mobileMenuOpen}
            className="inline-flex shrink-0 items-center justify-center rounded-lg border border-[#E5B95C] bg-[#F3D37A] p-2 text-[#3B0D11] shadow-sm transition hover:bg-[#F7DF97] active:scale-95 lg:hidden"
          >
            {mobileMenuOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
          </button>
        </div>

        {/* Mobile / tablet collapsible three-line menu */}
        {mobileMenuOpen && (
          <div className="relative z-10 mx-4 mt-1 mb-2.5 rounded-2xl border border-amber-200/25 bg-[#3B080C]/90 p-2.5 shadow-lg backdrop-blur-md sm:mx-6 lg:hidden">
            <button
              type="button"
              onClick={openProfileModal}
              className="mb-2 flex w-full items-center gap-2.5 rounded-xl border-b border-amber-200/15 px-2 pb-2 text-left transition hover:bg-white/10"
            >
              <div
                className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-[#F3D37A] text-[#3B0D11]"
                aria-hidden="true"
              >
                <User className="h-4 w-4" />
              </div>
              <div className="min-w-0 flex-1 leading-tight">
                <div className="truncate text-xs font-semibold text-white">
                  {user.account_type === "business" && user.organization_name
                    ? user.organization_name
                    : user.full_name}
                </div>
                <div className="text-[10px] font-medium uppercase tracking-wider text-[#F3D37A]">
                  {user.account_type === "business"
                    ? "Organization • Tap to edit"
                    : `${user.role === "user" ? "Personal" : user.role} • Tap to edit`}
                </div>
              </div>
            </button>

            <nav className="flex flex-col gap-1" aria-label="Mobile navigation">
              <Link
                href="/dashboard"
                onClick={() => setMobileMenuOpen(false)}
                className={`flex items-center gap-2.5 rounded-xl px-3 py-2 text-sm font-medium transition ${pathname === "/dashboard"
                  ? "bg-[#F3D37A] font-semibold text-[#3B0D11] shadow-sm"
                  : "text-amber-50/90 hover:bg-white/10 hover:text-white"
                  }`}
              >
                <LayoutDashboard className="h-4 w-4 shrink-0" />
                Dashboard
              </Link>
              <Link
                href="/saved"
                onClick={() => setMobileMenuOpen(false)}
                className={`flex items-center gap-2.5 rounded-xl px-3 py-2 text-sm font-medium transition ${pathname === "/saved"
                  ? "bg-[#F3D37A] font-semibold text-[#3B0D11] shadow-sm"
                  : "text-amber-50/90 hover:bg-white/10 hover:text-white"
                  }`}
              >
                <BookMarked className="h-4 w-4 shrink-0" />
                Saved Kundlis
              </Link>
              <Link
                href="/plans"
                onClick={() => setMobileMenuOpen(false)}
                className={`flex items-center gap-2.5 rounded-xl px-3 py-2 text-sm font-medium transition ${pathname === "/plans"
                  ? "bg-[#F3D37A] font-semibold text-[#3B0D11] shadow-sm"
                  : "text-amber-50/90 hover:bg-white/10 hover:text-white"
                  }`}
              >
                <CreditCard className="h-4 w-4 shrink-0" />
                Plans
              </Link>
              <Link
                href="/settings"
                onClick={() => setMobileMenuOpen(false)}
                className={`flex items-center gap-2.5 rounded-xl px-3 py-2 text-sm font-medium transition ${pathname === "/settings"
                  ? "bg-[#F3D37A] font-semibold text-[#3B0D11] shadow-sm"
                  : "text-amber-50/90 hover:bg-white/10 hover:text-white"
                  }`}
              >
                <SettingsIcon className="h-4 w-4 shrink-0" />
                Settings
              </Link>
            </nav>

            <div className="mt-2 border-t border-amber-200/15 pt-2">
              <button
                type="button"
                onClick={() => {
                  setMobileMenuOpen(false);
                  setSignOutConfirmOpen(true);
                }}
                className="flex w-full items-center gap-2.5 rounded-xl border border-amber-200/30 bg-white/5 px-3 py-2 text-sm font-medium text-amber-50 transition hover:border-amber-200/60 hover:bg-white/15"
              >
                <LogOut className="h-4 w-4 shrink-0 text-[#F3D37A]" />
                Sign Out
              </button>
            </div>
          </div>
        )}

      </header>

      <main className="mx-auto w-full max-w-7xl flex-1 px-4 py-1 sm:px-6 sm:py-1.5">
        {children({
          user,
          orgSettings,
          refreshSettings: async () => {
            const updated = await api.getSettings();
            setOrgSettings(updated);
          },
        })}
      </main>

      <footer className="relative mt-auto overflow-x-clip text-amber-50">
        {/* Full-width arched maroon footer backdrop with golden top border */}
        <div className="pointer-events-none absolute inset-0 z-0" aria-hidden="true">
          <svg
            className="h-full w-full"
            viewBox="0 0 1440 160"
            preserveAspectRatio="none"
          >
            <defs>
              <linearGradient id="vjsp-footer-bg" x1="0%" y1="0%" x2="100%" y2="0%">
                <stop offset="0%" stopColor="#3D090D" />
                <stop offset="30%" stopColor="#581015" />
                <stop offset="50%" stopColor="#65151B" />
                <stop offset="70%" stopColor="#581015" />
                <stop offset="100%" stopColor="#3D090D" />
              </linearGradient>
            </defs>
            <path
              d="M0,18 Q720,-2 1440,18 L1440,160 L0,160 Z"
              fill="url(#vjsp-footer-bg)"
            />
            <path
              d="M0,18 Q720,-2 1440,18"
              fill="none"
              stroke="#E5B95C"
              strokeWidth="2.5"
              strokeOpacity="0.9"
            />
          </svg>
        </div>

        {/* Left Prayagraj riverside temple artwork cleanly inside the maroon footer */}
        {/* eslint-disable-next-line @next/next/no-img-element */}
        <img
          src="/images/footer-temple.png"
          alt=""
          aria-hidden="true"
          className="pointer-events-none absolute bottom-0 left-0 z-10 hidden h-[62px] w-auto select-none md:block lg:h-[68px]"
        />

        <div className="relative z-20 mx-auto max-w-[1400px] px-4 pt-3.5 pb-2 md:px-6 md:pt-2.5 md:pb-1 lg:px-8">
          {/* Mobile top centered diamond filigree ornament inside the red arch */}
          <div className="mx-auto mb-1.5 flex max-w-xs items-center justify-center gap-2.5 md:hidden" aria-hidden="true">
            <div className="h-px flex-1 bg-gradient-to-r from-transparent to-[#E5B95C]/70" />
            <svg className="h-3 w-3 shrink-0 text-[#E5B95C]" viewBox="0 0 24 24" fill="none">
              <path d="M12 2L14.3 5.3L12 8.6L9.7 5.3Z" stroke="currentColor" strokeWidth="1.6" />
              <path d="M12 15.4L14.3 18.7L12 22L9.7 18.7Z" stroke="currentColor" strokeWidth="1.6" />
              <path d="M2 12L5.3 9.7L8.6 12L5.3 14.3Z" stroke="currentColor" strokeWidth="1.6" />
              <path d="M15.4 12L18.7 9.7L22 12L18.7 14.3Z" stroke="currentColor" strokeWidth="1.6" />
              <circle cx="12" cy="12" r="1.3" fill="currentColor" />
            </svg>
            <div className="h-px flex-1 bg-gradient-to-l from-transparent to-[#E5B95C]/70" />
          </div>

          {/* Mobile: two-column row inside arch + centered legal row | Desktop: single horizontal row */}
          <div className="flex flex-col items-center gap-1.5 text-xs md:flex-row md:items-center md:justify-between md:gap-4 md:pl-48 lg:pl-56">
            <div className="flex w-full items-center justify-between gap-3 md:w-auto md:flex-nowrap md:justify-start md:gap-5">
              <div className="flex min-w-0 flex-1 items-center gap-2.5 md:flex-initial">
                <MapPin className="h-5 w-5 shrink-0 text-[#E5B95C] md:h-4 md:w-4" />
                <div className="min-w-0">
                  <div className="font-semibold leading-snug text-white">
                    {orgSettings.organization_name}
                  </div>
                  <div className="text-[11px] leading-snug text-amber-100/80">
                    {footerAddress}
                  </div>
                </div>
              </div>

              <div
                className="h-9 w-px shrink-0 bg-gradient-to-b from-transparent via-[#E5B95C]/75 to-transparent md:h-6"
                aria-hidden="true"
              />

              <div className="flex shrink-0 flex-col items-start gap-1 text-[11px] sm:text-xs md:flex-row md:items-center md:gap-5">
                <a
                  href={`mailto:${footerEmail}`}
                  className="inline-flex items-center gap-1.5 whitespace-nowrap text-amber-100/95 transition hover:text-[#F3D37A] sm:gap-2"
                >
                  <Mail className="h-4 w-4 shrink-0 text-[#E5B95C]" />
                  <span>{footerEmail}</span>
                </a>

                <div className="hidden h-6 w-px bg-[#E5B95C]/45 md:block" aria-hidden="true" />

                <a
                  href={`tel:${footerPhone.replace(/[^+\d]/g, "")}`}
                  className="inline-flex items-center gap-1.5 whitespace-nowrap text-amber-100/95 transition hover:text-[#F3D37A] sm:gap-2"
                >
                  <Phone className="h-4 w-4 shrink-0 text-[#E5B95C]" />
                  <span>{footerPhone}</span>
                </a>
              </div>
            </div>

            <div className="flex w-full flex-wrap items-center justify-center gap-x-3 gap-y-1 text-[11px] text-amber-100/90 md:w-auto md:justify-end md:whitespace-nowrap">
              <button
                type="button"
                onClick={() => setActiveFooterDoc("privacy")}
                className="transition hover:text-[#F3D37A]"
              >
                Privacy Policy
              </button>
              <span className="text-[#E5B95C]/45" aria-hidden="true">
                |
              </span>
              <button
                type="button"
                onClick={() => setActiveFooterDoc("terms")}
                className="transition hover:text-[#F3D37A]"
              >
                Terms &amp; Conditions
              </button>
              <span className="text-[#E5B95C]/45" aria-hidden="true">
                |
              </span>
              <button
                type="button"
                onClick={() => setActiveFooterDoc("help")}
                className="transition hover:text-[#F3D37A]"
              >
                Help
              </button>
            </div>
          </div>

          {/* Bottom horizontal gold line with diamond accents and centered lotus ornament */}
          <div className="mx-auto mt-1.5 flex max-w-xl items-center justify-center gap-2.5 md:mt-0.5 md:pl-32" aria-hidden="true">
            <div className="h-px flex-1 bg-gradient-to-r from-transparent to-[#E5B95C]/80" />
            <span className="h-1.5 w-1.5 shrink-0 rotate-45 bg-[#E5B95C]" />
            <svg className="h-3.5 w-8 shrink-0 text-[#E5B95C]" viewBox="0 0 80 28" fill="none">
              <path
                d="M40 3 C45 11 45 19 40 25 C35 19 35 11 40 3 Z M40 25 C31 21 26 14 25 7 C33 10 38 17 40 25 Z M40 25 C49 21 54 14 55 7 C47 10 42 17 40 25 Z M40 25 C28 24 19 19 13 13 C22 13 31 17 40 25 Z M40 25 C52 24 61 19 67 13 C58 13 49 17 40 25 Z"
                stroke="currentColor"
                strokeWidth="1.6"
                strokeLinejoin="round"
              />
            </svg>
            <span className="h-1.5 w-1.5 shrink-0 rotate-45 bg-[#E5B95C]" />
            <div className="h-px flex-1 bg-gradient-to-l from-transparent to-[#E5B95C]/80" />
          </div>
        </div>
      </footer>
      </div>

      {profileModalOpen && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-stone-950/50 p-4 backdrop-blur-md"
          role="dialog"
          aria-modal="true"
          aria-labelledby="account-profile-title"
          onClick={() => {
            if (!profileSaving) setProfileModalOpen(false);
          }}
        >
          <div
            className="w-full max-w-md rounded-2xl border-[1.5px] border-amber-500/85 bg-[#FFFCF7]/95 p-6 shadow-2xl ring-1 ring-inset ring-white/80 backdrop-blur-xl"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-start justify-between gap-3 border-b border-amber-200/70 pb-3">
              <div>
                <h2 id="account-profile-title" className="text-lg font-bold text-[#480D0D]">
                  Account Details
                </h2>
                <p className="text-xs text-stone-600">
                  Choose Organization or Personal User and update your contact details
                </p>
              </div>
              <button
                type="button"
                disabled={profileSaving}
                onClick={() => setProfileModalOpen(false)}
                aria-label="Close profile dialog"
                className="rounded-lg p-1 text-stone-400 hover:bg-amber-50 hover:text-stone-700"
              >
                <X className="h-4 w-4" />
              </button>
            </div>

            {/* 2 options: Organization or Personal User */}
            <div className="mt-4 grid grid-cols-2 gap-2.5">
              <button
                type="button"
                onClick={() => {
                  setProfileType("business");
                  setProfileError(null);
                  setProfileSuccess(null);
                }}
                className={`flex items-center justify-center gap-2 rounded-xl border px-3 py-2.5 text-sm font-semibold transition ${
                  profileType === "business"
                    ? "border-[#701414] bg-[#701414] text-white shadow-sm"
                    : "border-stone-200 bg-white text-stone-700 hover:bg-amber-50"
                }`}
              >
                <Building2 className={`h-4 w-4 ${profileType === "business" ? "text-[#F3D37A]" : "text-amber-700"}`} />
                Organization
              </button>
              <button
                type="button"
                onClick={() => {
                  setProfileType("personal");
                  setProfileError(null);
                  setProfileSuccess(null);
                }}
                className={`flex items-center justify-center gap-2 rounded-xl border px-3 py-2.5 text-sm font-semibold transition ${
                  profileType === "personal"
                    ? "border-[#701414] bg-[#701414] text-white shadow-sm"
                    : "border-stone-200 bg-white text-stone-700 hover:bg-amber-50"
                }`}
              >
                <User className={`h-4 w-4 ${profileType === "personal" ? "text-[#F3D37A]" : "text-amber-700"}`} />
                Personal User
              </button>
            </div>

            <form onSubmit={handleSaveProfile} className="mt-4 space-y-3" noValidate>
              {profileError && (
                <div role="alert" className="rounded-xl border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-800">
                  {profileError}
                </div>
              )}
              {profileSuccess && (
                <div className="flex items-center gap-1.5 rounded-xl border border-emerald-200 bg-emerald-50 px-3 py-2 text-xs text-emerald-900">
                  <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-700" />
                  <span>{profileSuccess}</span>
                </div>
              )}

              {profileType === "business" ? (
                <>
                  <div>
                    <label className="block text-xs font-semibold text-stone-700">Organization Name</label>
                    <input
                      type="text"
                      value={profileOrgName}
                      onChange={(e) => setProfileOrgName(e.target.value)}
                      placeholder="Enter organization name"
                      className="mt-1 w-full rounded-xl border border-stone-200 bg-white px-3 py-2 text-sm text-stone-900 focus:border-amber-400 focus:outline-none focus:ring-2 focus:ring-amber-200"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-semibold text-stone-700">Organization Head Name</label>
                    <input
                      type="text"
                      value={profileHeadName}
                      onChange={(e) => setProfileHeadName(e.target.value)}
                      placeholder="Enter head / contact person name"
                      className="mt-1 w-full rounded-xl border border-stone-200 bg-white px-3 py-2 text-sm text-stone-900 focus:border-amber-400 focus:outline-none focus:ring-2 focus:ring-amber-200"
                    />
                  </div>
                </>
              ) : (
                <div>
                  <label className="block text-xs font-semibold text-stone-700">Name</label>
                  <input
                    type="text"
                    value={profileName}
                    onChange={(e) => setProfileName(e.target.value)}
                    placeholder="Enter your full name"
                    className="mt-1 w-full rounded-xl border border-stone-200 bg-white px-3 py-2 text-sm text-stone-900 focus:border-amber-400 focus:outline-none focus:ring-2 focus:ring-amber-200"
                  />
                </div>
              )}

              <div>
                <label className="block text-xs font-semibold text-stone-700">Phone Number</label>
                <input
                  type="tel"
                  value={profileMobile}
                  onChange={(e) => setProfileMobile(e.target.value)}
                  placeholder="Enter phone number"
                  className="mt-1 w-full rounded-xl border border-stone-200 bg-white px-3 py-2 text-sm text-stone-900 focus:border-amber-400 focus:outline-none focus:ring-2 focus:ring-amber-200"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-stone-700">
                  Registered Email <span className="font-normal text-stone-400">(from registration)</span>
                </label>
                <input
                  type="email"
                  value={user.email}
                  readOnly
                  disabled
                  className="mt-1 w-full cursor-not-allowed rounded-xl border border-stone-200 bg-stone-100 px-3 py-2 text-sm text-stone-600"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-stone-700">Address</label>
                <textarea
                  rows={2}
                  value={profileAddress}
                  onChange={(e) => setProfileAddress(e.target.value)}
                  placeholder="Enter address"
                  className="mt-1 w-full rounded-xl border border-stone-200 bg-white px-3 py-2 text-sm text-stone-900 focus:border-amber-400 focus:outline-none focus:ring-2 focus:ring-amber-200"
                />
              </div>

              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  disabled={profileSaving}
                  onClick={() => setProfileModalOpen(false)}
                  className="rounded-xl border border-stone-200 bg-white px-4 py-2 text-xs font-semibold text-stone-700 hover:bg-stone-50"
                >
                  Close
                </button>
                <button
                  type="submit"
                  disabled={profileSaving}
                  className="rounded-xl bg-[#701414] px-5 py-2 text-xs font-semibold text-white shadow-sm hover:bg-[#480D0D] disabled:opacity-60"
                >
                  {profileSaving ? "Saving..." : "Save Details"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {activeFooterDoc && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4"
          role="dialog"
          aria-modal="true"
          aria-labelledby="footer-doc-title"
          onClick={() => setActiveFooterDoc(null)}
        >
          <div
            className="w-full max-w-md rounded-2xl border border-stone-200 bg-white p-6 shadow-xl"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center justify-between border-b border-stone-100 pb-3">
              <h2 id="footer-doc-title" className="text-base font-bold text-stone-900">
                {FOOTER_DOC_CONTENT[activeFooterDoc].title}
              </h2>
              <button
                type="button"
                onClick={() => setActiveFooterDoc(null)}
                aria-label="Close dialog"
                className="rounded-lg p-1 text-stone-400 hover:bg-stone-100 hover:text-stone-700"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
            <div className="mt-4 space-y-2.5 text-sm leading-relaxed text-stone-600">
              {FOOTER_DOC_CONTENT[activeFooterDoc].body.map((para, idx) => (
                <p key={idx}>{para}</p>
              ))}
            </div>
            <div className="mt-5 flex justify-end">
              <button
                type="button"
                onClick={() => setActiveFooterDoc(null)}
                className="rounded-lg bg-[#5F1218] px-4 py-2 text-xs font-semibold text-white hover:bg-[#430A0E]"
              >
                Close
              </button>
            </div>
          </div>
        </div>
      )}
      {signOutConfirmOpen && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-stone-950/50 p-4 backdrop-blur-xs"
          role="dialog"
          aria-modal="true"
          aria-labelledby="logout-modal-title"
          onClick={() => {
            if (!signingOut) setSignOutConfirmOpen(false);
          }}
        >
          <div
            className="w-full max-w-[330px] rounded-2xl border border-red-100 bg-gradient-to-br from-white via-[#FFFDFB] to-[#FEECEB] px-7 py-7 text-center shadow-2xl"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="mx-auto flex h-16 w-16 items-center justify-center rounded-full bg-red-100/80">
              <div className="flex h-12 w-12 items-center justify-center rounded-full bg-red-600 text-white shadow-sm">
                <LogOut className="h-5 w-5 -scale-x-100" />
              </div>
            </div>

            <h3 id="logout-modal-title" className="mt-4 text-xl font-bold text-[#2D3142]">
              Logout
            </h3>
            <p className="mt-1.5 text-xs text-[#6B7280] sm:text-sm">
              Are you sure you want to logout?
            </p>

            <div className="mt-7 grid grid-cols-2 items-center gap-3">
              <button
                type="button"
                disabled={signingOut}
                onClick={() => setSignOutConfirmOpen(false)}
                className="rounded-xl py-2.5 text-sm font-semibold text-stone-600 transition hover:bg-red-50/80 hover:text-stone-900 disabled:opacity-50"
              >
                Cancel
              </button>
              <button
                type="button"
                disabled={signingOut}
                onClick={handleSignOut}
                className="rounded-xl bg-red-600 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-red-700 disabled:opacity-60"
              >
                {signingOut ? "Logging out..." : "Logout"}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

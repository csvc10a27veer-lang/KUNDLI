"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import {
  BookMarked,
  Clock,
  LayoutDashboard,
  LogOut,
  Mail,
  MapPin,
  Phone,
  Settings as SettingsIcon,
  User,
  X,
} from "lucide-react";
import { api, ApiError } from "@/lib/api";
import type { OrganizationSettings, UserPublic } from "@/types";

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

export function AppShell({ children }: AppShellProps) {
  const pathname = usePathname();
  const router = useRouter();
  const [user, setUser] = useState<UserPublic | null>(null);
  const [orgSettings, setOrgSettings] = useState<OrganizationSettings | null>(null);
  const [expiresAt, setExpiresAt] = useState<Date | null>(null);
  const [minutesLeft, setMinutesLeft] = useState<number | null>(null);
  const [loading, setLoading] = useState(true);
  const [activeFooterDoc, setActiveFooterDoc] = useState<FooterDocKey | null>(null);
  const [signOutConfirmOpen, setSignOutConfirmOpen] = useState(false);
  const [signingOut, setSigningOut] = useState(false);

  const loadSessionAndSettings = async () => {
    try {
      const [me, settings] = await Promise.all([api.me(), api.getSettings()]);
      setUser(me.user);
      setExpiresAt(new Date(me.session_expires_at));
      setOrgSettings(settings);
    } catch (err) {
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
    loadSessionAndSettings();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [pathname]);

  useEffect(() => {
    if (!expiresAt) return;
    const tick = () => {
      const diffMs = expiresAt.getTime() - Date.now();
      const mins = Math.max(0, Math.ceil(diffMs / 60000));
      setMinutesLeft(mins);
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
    setSignOutConfirmOpen(false);
    setSigningOut(false);
    router.replace("/login");
  };

  if (loading || !user || !orgSettings) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-parchment">
        <div className="rounded-xl border border-stone-200 bg-white px-6 py-4 text-sm text-stone-600 shadow-sm">
          Verifying staff session...
        </div>
      </div>
    );
  }

  const logoSrc = orgSettings.has_logo ? "/api/settings/logo" : "/images/vjsp-logo.png";
  const footerAddress = orgSettings.address?.trim() || "Prayagraj, Uttar Pradesh, India";
  const footerEmail = orgSettings.email?.trim() || "support@vjsp.org";
  const footerPhone = orgSettings.phone?.trim() || "+91 98765 43210";

  return (
    <div className="flex min-h-screen flex-col bg-parchment">
      <header
        className="sticky top-0 z-30 overflow-hidden text-white"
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
          className="pointer-events-none absolute left-0 top-0 h-20 w-auto opacity-80"
        />
        {/* eslint-disable-next-line @next/next/no-img-element */}
        <img
          src="/images/corner-mandala.png"
          alt=""
          aria-hidden="true"
          className="pointer-events-none absolute right-0 top-0 h-20 w-auto -scale-x-100 opacity-80"
        />

        <div className="relative z-10 mx-auto flex w-full max-w-[1400px] flex-wrap items-center justify-between gap-x-4 gap-y-2.5 px-4 pt-2.5 pb-1.5 sm:px-6 lg:flex-nowrap lg:px-8">
          {/* Left: Circular seal logo + organization title */}
          <div className="flex min-w-0 items-center gap-4">
            <Link href="/dashboard" className="group flex min-w-0 items-center gap-3">
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img
                src={logoSrc}
                alt={orgSettings.organization_name}
                className="h-14 w-14 shrink-0 rounded-full object-contain drop-shadow-[0_2px_6px_rgba(0,0,0,0.45)] transition-transform group-hover:scale-105 sm:h-16 sm:w-16"
              />
              <div className="min-w-0">
                <span className="block truncate text-sm font-semibold tracking-tight text-white sm:text-base">
                  {orgSettings.organization_name}
                </span>
                <span className="block truncate text-[11px] text-amber-200/80 sm:text-xs">
                  {orgSettings.tagline || "Kundli Generation & Archive Portal"}
                </span>
              </div>
            </Link>
            <div className="hidden h-7 w-px shrink-0 bg-amber-200/25 xl:block" aria-hidden="true" />
          </div>

          {/* Center: Primary navigation */}
          <nav className="flex shrink-0 items-center gap-1 sm:gap-1.5" aria-label="Primary navigation">
            <Link
              href="/dashboard"
              className={`inline-flex items-center gap-1.5 whitespace-nowrap rounded-lg px-3 py-2 text-sm font-medium transition sm:px-3.5 ${
                pathname === "/dashboard"
                  ? "bg-[#F3D37A] font-semibold text-[#3B0D11] shadow-xs"
                  : "text-amber-50/90 hover:bg-white/10 hover:text-white"
              }`}
            >
              <LayoutDashboard className="h-4 w-4 shrink-0" />
              Dashboard
            </Link>
            <Link
              href="/saved"
              className={`inline-flex items-center gap-1.5 whitespace-nowrap rounded-lg px-3 py-2 text-sm font-medium transition sm:px-3.5 ${
                pathname === "/saved"
                  ? "bg-[#F3D37A] font-semibold text-[#3B0D11] shadow-xs"
                  : "text-amber-50/90 hover:bg-white/10 hover:text-white"
              }`}
            >
              <BookMarked className="h-4 w-4 shrink-0" />
              Saved Kundlis
            </Link>
            <Link
              href="/settings"
              title="Organization Branding & Calculation Settings"
              className={`inline-flex items-center gap-1.5 whitespace-nowrap rounded-lg px-3 py-2 text-sm font-medium transition sm:px-3.5 ${
                pathname === "/settings"
                  ? "bg-[#F3D37A] font-semibold text-[#3B0D11] shadow-xs"
                  : "text-amber-50/90 hover:bg-white/10 hover:text-white"
              }`}
            >
              <SettingsIcon className="h-4 w-4 shrink-0" />
              <span className="hidden md:inline">Settings</span>
            </Link>
          </nav>

          {/* Right: Session timer, user profile, sign out */}
          <div className="flex shrink-0 items-center gap-2.5 sm:gap-3">
            <div className="hidden h-7 w-px bg-amber-200/25 xl:block" aria-hidden="true" />
            {minutesLeft !== null && (
              <span
                className="hidden items-center gap-1.5 whitespace-nowrap rounded-full border border-amber-200/35 bg-black/20 px-3 py-1 text-xs font-medium text-amber-100 xl:inline-flex"
                title="Automatic inactivity session timeout"
              >
                <Clock className="h-3.5 w-3.5 shrink-0 text-[#F3D37A]" />
                {minutesLeft}m left
              </span>
            )}
            <div className="hidden h-7 w-px bg-amber-200/25 sm:block" aria-hidden="true" />
            <div className="flex items-center gap-2.5">
              <div className="hidden text-right leading-tight sm:block">
                <div className="whitespace-nowrap text-xs font-semibold text-white">{user.full_name}</div>
                <div className="text-[10px] font-medium uppercase tracking-wider text-[#F3D37A]">
                  {user.role}
                </div>
              </div>
              <div
                className="hidden h-8 w-8 shrink-0 items-center justify-center rounded-full bg-[#F3D37A] text-[#3B0D11] shadow-xs sm:flex"
                aria-hidden="true"
              >
                <User className="h-4 w-4" />
              </div>
            </div>
            <button
              type="button"
              onClick={() => setSignOutConfirmOpen(true)}
              className="inline-flex items-center gap-1.5 whitespace-nowrap rounded-lg border border-amber-200/40 bg-white/5 px-3 py-1.5 text-xs font-medium text-amber-50 transition hover:border-amber-200/75 hover:bg-white/15"
            >
              <LogOut className="h-3.5 w-3.5 shrink-0 text-[#F3D37A]" />
              Sign Out
            </button>
          </div>
        </div>

        {/* Golden curved bottom wave */}
        <svg
          className="pointer-events-none relative z-10 block h-3 w-full"
          viewBox="0 0 1440 24"
          preserveAspectRatio="none"
          aria-hidden="true"
        >
          <path
            d="M0,4 C360,24 1080,24 1440,4 L1440,24 L0,24 Z"
            fill="#FAF8F4"
          />
          <path
            d="M0,4 C360,24 1080,24 1440,4"
            fill="none"
            stroke="#E5B95C"
            strokeWidth="2.5"
            strokeOpacity="0.85"
          />
        </svg>
      </header>

      <main className="mx-auto w-full max-w-7xl flex-1 px-4 py-1.5 sm:px-6 sm:py-2">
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
        {/* Curved maroon footer backdrop fading cleanly behind the left temple sunset */}
        <div
          className="pointer-events-none absolute inset-0 z-0 sm:[mask-image:linear-gradient(90deg,transparent_0%,transparent_10%,black_21%,black_100%)] sm:[-webkit-mask-image:linear-gradient(90deg,transparent_0%,transparent_10%,black_21%,black_100%)]"
          aria-hidden="true"
        >
          <svg
            className="h-full w-full"
            viewBox="0 0 1440 120"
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
              d="M0,26 C360,2 1080,2 1440,20 L1440,120 L0,120 Z"
              fill="url(#vjsp-footer-bg)"
            />
          </svg>
        </div>

        {/* Left Prayagraj riverside temple artwork from reference design */}
        {/* eslint-disable-next-line @next/next/no-img-element */}
        <img
          src="/images/footer-temple.png"
          alt=""
          aria-hidden="true"
          className="pointer-events-none absolute bottom-0 left-0 z-10 hidden h-[94px] w-auto select-none sm:block md:h-[104px]"
        />

        <div className="relative z-20 mx-auto max-w-[1400px] px-4 pt-3 pb-1 sm:px-6 lg:px-8">
          <div className="flex flex-col items-start justify-between gap-2.5 text-xs md:flex-row md:items-center md:pl-52 lg:pl-60">
            <div className="flex flex-wrap items-center gap-x-5 gap-y-2">
              <div className="flex items-start gap-2.5">
                <MapPin className="mt-0.5 h-4 w-4 shrink-0 fill-[#F3D37A] text-[#430A0E]" />
                <div>
                  <div className="font-semibold text-white">{orgSettings.organization_name}</div>
                  <div className="text-[11px] text-amber-100/80">{footerAddress}</div>
                </div>
              </div>

              <div className="hidden h-6 w-px bg-[#E5B95C]/45 sm:block" aria-hidden="true" />

              <a
                href={`mailto:${footerEmail}`}
                className="inline-flex items-center gap-2 text-amber-100/95 transition hover:text-[#F3D37A]"
              >
                <Mail className="h-4 w-4 shrink-0 text-[#F3D37A]" />
                <span>{footerEmail}</span>
              </a>

              <div className="hidden h-6 w-px bg-[#E5B95C]/45 sm:block" aria-hidden="true" />

              <a
                href={`tel:${footerPhone.replace(/[^+\d]/g, "")}`}
                className="inline-flex items-center gap-2 text-amber-100/95 transition hover:text-[#F3D37A]"
              >
                <Phone className="h-4 w-4 shrink-0 fill-[#F3D37A] text-[#F3D37A]" />
                <span>{footerPhone}</span>
              </a>
            </div>

            <div className="flex items-center gap-3 text-[11px] text-amber-100/90">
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

          {/* Bottom horizontal gold line with centered lotus ornament */}
          <div className="mt-1 flex items-center justify-center gap-2.5 md:pl-32" aria-hidden="true">
            <div className="h-px w-40 bg-gradient-to-r from-transparent to-[#E5B95C]/75 sm:w-56" />
            <svg className="h-4 w-10 shrink-0 text-[#E5B95C]/90" viewBox="0 0 80 28" fill="none">
              <path
                d="M40 3 C45 11 45 19 40 25 C35 19 35 11 40 3 Z M40 25 C31 21 26 14 25 7 C33 10 38 17 40 25 Z M40 25 C49 21 54 14 55 7 C47 10 42 17 40 25 Z M40 25 C28 24 19 19 13 13 C22 13 31 17 40 25 Z M40 25 C52 24 61 19 67 13 C58 13 49 17 40 25 Z"
                stroke="currentColor"
                strokeWidth="1.6"
                strokeLinejoin="round"
              />
            </svg>
            <div className="h-px w-40 bg-gradient-to-l from-transparent to-[#E5B95C]/75 sm:w-56" />
          </div>
        </div>
      </footer>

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

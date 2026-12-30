"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import {
  BarChart3,
  CreditCard,
  LogOut,
  Menu,
  Receipt,
  Ticket,
  User,
  Users,
  X,
} from "lucide-react";
import { api, ApiError } from "@/lib/api";
import type { PublicBranding, UserPublic } from "@/types";

const ADMIN_TABS = [
  { href: "/admin", label: "Overview", icon: BarChart3 },
  { href: "/admin/users", label: "Users", icon: Users },
  { href: "/admin/plans", label: "Plans", icon: CreditCard },
  { href: "/admin/payments", label: "Payments", icon: Receipt },
  { href: "/admin/coupons", label: "Coupons", icon: Ticket },
];

const DEFAULT_ADMIN_BRANDING: PublicBranding = {
  organization_name: "Vedic Marg",
  organization_name_hi: "वैदिक मार्ग",
  tagline: "Admin Console",
  primary_color: "#701414",
  secondary_color: "#F4C542",
  accent_color: "#FFF4E4",
  has_logo: false,
  logo_shape: "square",
};

// Module-level cache prevents "Verifying session..." flash across admin tabs
let cachedAdminUser: UserPublic | null = null;
let cachedAdminBranding: PublicBranding | null = null;
let cachedAdminExpiresAt: Date | null = null;

function clearAdminShellCache() {
  cachedAdminUser = null;
  cachedAdminBranding = null;
  cachedAdminExpiresAt = null;
}

export function AdminShell({
  children,
}: {
  children: (user: UserPublic) => React.ReactNode;
}) {
  const pathname = usePathname();
  const router = useRouter();
  const [user, setUser] = useState<UserPublic | null>(() => cachedAdminUser);
  const [branding, setBranding] = useState<PublicBranding>(() => cachedAdminBranding || DEFAULT_ADMIN_BRANDING);
  const [expiresAt, setExpiresAt] = useState<Date | null>(() => cachedAdminExpiresAt);
  const [loading, setLoading] = useState(() => !cachedAdminUser);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [signOutConfirmOpen, setSignOutConfirmOpen] = useState(false);
  const [signingOut, setSigningOut] = useState(false);

  useEffect(() => {
    setMobileMenuOpen(false);
    let cancelled = false;

    const verify = async () => {
      try {
        const [me, pub] = await Promise.all([api.me(), api.getPublicBranding()]);
        if (cancelled) return;
        if (me.user.role !== "admin") {
          clearAdminShellCache();
          router.replace("/dashboard");
          return;
        }
        const nextExp = new Date(me.session_expires_at);
        cachedAdminUser = me.user;
        cachedAdminExpiresAt = nextExp;
        cachedAdminBranding = pub;
        setUser(me.user);
        setExpiresAt(nextExp);
        setBranding(pub);
      } catch (err) {
        if (cancelled) return;
        clearAdminShellCache();
        if (err instanceof ApiError && err.status === 401) {
          router.replace("/login?reason=session_expired");
          return;
        }
        router.replace("/login");
      } finally {
        if (!cancelled) setLoading(false);
      }
    };

    verify();
    return () => {
      cancelled = true;
    };
  }, [pathname, router]);

  useEffect(() => {
    if (!expiresAt) return;
    const tick = () => {
      if (expiresAt.getTime() - Date.now() <= 0) {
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
    clearAdminShellCache();
    setSignOutConfirmOpen(false);
    setSigningOut(false);
    router.replace("/login");
  };

  if (loading || !user) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-parchment">
        <div className="rounded-xl border border-stone-200 bg-white px-6 py-4 text-sm text-stone-600 shadow-sm">
          Verifying admin session...
        </div>
      </div>
    );
  }

  const logoSrc = branding.has_logo
    ? `/api/settings/logo?t=${encodeURIComponent(branding.updated_at || "1")}`
    : "/images/vjsp-logo.png?v=2";

  return (
    <div
      className="flex min-h-screen flex-col"
      style={{
        background:
          "radial-gradient(circle at 18% 18%, rgba(244, 197, 66, 0.08) 0%, transparent 45%), radial-gradient(circle at 84% 72%, rgba(217, 119, 6, 0.05) 0%, transparent 48%), linear-gradient(180deg, #FFFFFF 0%, #FDFBF5 55%, #FAF4E6 100%)",
      }}
    >
      <header
        className="sticky top-0 z-30 overflow-hidden border-b-2 border-[#E5B95C]/90 text-white shadow-sm"
        style={{
          background:
            "linear-gradient(90deg, #430A0E 0%, #5F1218 28%, #6D181E 50%, #5F1218 72%, #430A0E 100%)",
        }}
      >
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
          {/* Left: Organization Seal + Admin Console label */}
          <div className="flex min-w-0 flex-1 items-center gap-4 lg:flex-initial">
            <Link href="/admin" className="group flex min-w-0 items-center gap-2.5 sm:gap-3">
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img
                src={logoSrc}
                alt={branding.organization_name}
                className={`h-10 w-10 shrink-0 drop-shadow-[0_2px_6px_rgba(0,0,0,0.45)] transition-transform group-hover:scale-105 sm:h-11 sm:w-11 lg:h-12 lg:w-12 ${
                  branding.logo_shape === "square"
                    ? "rounded-lg bg-white/95 object-cover"
                    : "rounded-full object-contain"
                }`}
              />
              <div className="min-w-0">
                <span className="block truncate text-sm font-semibold tracking-tight text-white sm:text-[15px]">
                  {branding.organization_name}
                </span>
                <span className="block truncate text-[10px] font-medium text-[#F3D37A] sm:text-[11px]">
                  Admin Console
                </span>
              </div>
            </Link>
            <div className="hidden h-6 w-px shrink-0 bg-amber-200/25 xl:block" aria-hidden="true" />
          </div>

          {/* Center: Separate Admin navigation (desktop) */}
          <nav className="hidden shrink-0 items-center gap-1.5 lg:flex" aria-label="Admin navigation">
            {ADMIN_TABS.map((tab) => {
              const Icon = tab.icon;
              const active = pathname === tab.href;
              return (
                <Link
                  key={tab.href}
                  href={tab.href}
                  className={`inline-flex items-center gap-1.5 whitespace-nowrap rounded-lg px-3 py-1.5 text-sm font-medium transition ${active
                    ? "bg-[#F3D37A] font-semibold text-[#3B0D11] shadow-sm"
                    : "text-amber-50/90 hover:bg-white/10 hover:text-white"
                    }`}
                >
                  <Icon className="h-4 w-4 shrink-0" />
                  {tab.label}
                </Link>
              );
            })}
          </nav>

          {/* Right: Admin user & sign out (desktop) */}
          <div className="hidden shrink-0 items-center gap-3 lg:flex">
            <div className="h-7 w-px bg-amber-200/25" aria-hidden="true" />
            <div className="flex items-center gap-2.5">
              <div className="text-right leading-tight">
                <div className="whitespace-nowrap text-xs font-semibold text-white">{user.full_name}</div>
                <div className="text-[10px] font-medium uppercase tracking-wider text-[#F3D37A]">
                  Administrator
                </div>
              </div>
              <div
                className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-[#F3D37A] text-[#3B0D11] shadow-sm"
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

          {/* Mobile / tablet three-line menu toggle */}
          <button
            type="button"
            onClick={() => setMobileMenuOpen((prev) => !prev)}
            aria-label={mobileMenuOpen ? "Close admin menu" : "Open admin menu"}
            aria-expanded={mobileMenuOpen}
            className="inline-flex shrink-0 items-center justify-center rounded-lg border border-[#E5B95C] bg-[#F3D37A] p-2 text-[#3B0D11] shadow-sm transition hover:bg-[#F7DF97] active:scale-95 lg:hidden"
          >
            {mobileMenuOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
          </button>
        </div>

        {/* Mobile / tablet collapsible menu */}
        {mobileMenuOpen && (
          <div className="relative z-10 mx-4 mt-1 mb-2.5 rounded-2xl border border-amber-200/25 bg-[#3B080C]/90 p-2.5 shadow-lg backdrop-blur-md sm:mx-6 lg:hidden">
            <div className="mb-2 flex items-center gap-2.5 border-b border-amber-200/15 px-2 pb-2">
              <div
                className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-[#F3D37A] text-[#3B0D11]"
                aria-hidden="true"
              >
                <User className="h-4 w-4" />
              </div>
              <div className="min-w-0 flex-1 leading-tight">
                <div className="truncate text-xs font-semibold text-white">{user.full_name}</div>
                <div className="text-[10px] font-medium uppercase tracking-wider text-[#F3D37A]">
                  Administrator
                </div>
              </div>
            </div>

            <nav className="flex flex-col gap-1" aria-label="Mobile admin navigation">
              {ADMIN_TABS.map((tab) => {
                const Icon = tab.icon;
                const active = pathname === tab.href;
                return (
                  <Link
                    key={tab.href}
                    href={tab.href}
                    onClick={() => setMobileMenuOpen(false)}
                    className={`flex items-center gap-2.5 rounded-xl px-3 py-2 text-sm font-medium transition ${active
                      ? "bg-[#F3D37A] font-semibold text-[#3B0D11] shadow-sm"
                      : "text-amber-50/90 hover:bg-white/10 hover:text-white"
                      }`}
                  >
                    <Icon className="h-4 w-4 shrink-0" />
                    {tab.label}
                  </Link>
                );
              })}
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

      <main className="mx-auto w-full max-w-7xl flex-1 px-4 py-3 sm:px-6 sm:py-4">
        {children(user)}
      </main>

      <footer className="border-t border-amber-500/30 bg-[#430A0E] py-2.5 text-center text-xs text-amber-100/85">
        {branding.organization_name} • Admin Console
      </footer>

      {signOutConfirmOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4 backdrop-blur-sm">
          <div
            role="dialog"
            aria-modal="true"
            aria-labelledby="admin-signout-title"
            className="w-full max-w-sm rounded-2xl border border-amber-300 bg-white p-6 shadow-xl"
          >
            <h3 id="admin-signout-title" className="text-base font-bold text-[#480D0D]">
              Sign out of Admin Console?
            </h3>
            <p className="mt-2 text-sm text-stone-600">
              You will be returned to the sign-in screen.
            </p>
            <div className="mt-5 flex justify-end gap-2">
              <button
                type="button"
                disabled={signingOut}
                onClick={() => setSignOutConfirmOpen(false)}
                className="rounded-xl border border-stone-200 bg-white px-4 py-2 text-xs font-semibold text-stone-700 hover:bg-stone-50"
              >
                Cancel
              </button>
              <button
                type="button"
                disabled={signingOut}
                onClick={handleSignOut}
                className="rounded-xl bg-[#701414] px-4 py-2 text-xs font-semibold text-white hover:bg-[#480D0D] disabled:opacity-60"
              >
                {signingOut ? "Signing out..." : "Sign Out"}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

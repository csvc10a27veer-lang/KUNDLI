"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { BookMarked, Clock, LayoutDashboard, LogOut, Settings as SettingsIcon, Sparkles } from "lucide-react";
import { api, ApiError } from "@/lib/api";
import type { OrganizationSettings, UserPublic } from "@/types";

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
    try {
      await api.logout();
    } catch {
      // Ignore network errors on sign out
    }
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

  return (
    <div className="flex min-h-screen flex-col bg-parchment">
      <header className="sticky top-0 z-30 border-b border-stone-200/90 bg-white/95 backdrop-blur-sm">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-4 py-3 sm:px-6">
          <Link href="/dashboard" className="flex items-center gap-3">
            {orgSettings.has_logo ? (
              // eslint-disable-next-line @next/next/no-img-element
              <img
                src="/api/settings/logo"
                alt={orgSettings.organization_name}
                className="h-10 w-10 rounded-lg border border-stone-200 object-contain bg-white p-0.5"
              />
            ) : (
              <div
                className="flex h-10 w-10 items-center justify-center rounded-lg border border-amber-300 bg-amber-50 text-terracotta"
                aria-hidden="true"
              >
                <Sparkles className="h-5 w-5" />
              </div>
            )}
            <div>
              <span className="block text-sm font-bold tracking-tight text-stone-900 sm:text-base">
                {orgSettings.organization_name}
              </span>
              <span className="block text-xs text-stone-500">
                {orgSettings.tagline || "Kundli Generation & Archive Portal"}
              </span>
            </div>
          </Link>

          <nav className="flex items-center gap-1.5" aria-label="Primary navigation">
            <Link
              href="/dashboard"
              className={`inline-flex items-center gap-1.5 rounded-lg px-3.5 py-2 text-sm font-medium transition ${
                pathname === "/dashboard"
                  ? "bg-terracotta text-white shadow-xs"
                  : "text-stone-700 hover:bg-stone-100"
              }`}
            >
              <LayoutDashboard className="h-4 w-4" />
              Dashboard
            </Link>
            <Link
              href="/saved"
              className={`inline-flex items-center gap-1.5 rounded-lg px-3.5 py-2 text-sm font-medium transition ${
                pathname === "/saved"
                  ? "bg-terracotta text-white shadow-xs"
                  : "text-stone-700 hover:bg-stone-100"
              }`}
            >
              <BookMarked className="h-4 w-4" />
              Saved Kundlis
            </Link>
            <Link
              href="/settings"
              title="Organization Branding & Calculation Settings"
              className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-2 text-sm font-medium transition ${
                pathname === "/settings"
                  ? "bg-stone-800 text-white"
                  : "text-stone-600 hover:bg-stone-100"
              }`}
            >
              <SettingsIcon className="h-4 w-4" />
              <span className="hidden md:inline">Settings</span>
            </Link>
          </nav>

          <div className="flex items-center gap-3">
            {minutesLeft !== null && (
              <span
                className="hidden items-center gap-1 rounded-full border border-stone-200 bg-stone-50 px-2.5 py-1 text-xs text-stone-600 lg:inline-flex"
                title="Automatic inactivity session timeout"
              >
                <Clock className="h-3.5 w-3.5 text-saffron" />
                {minutesLeft}m left
              </span>
            )}
            <div className="hidden text-right sm:block">
              <div className="text-xs font-semibold text-stone-900">{user.full_name}</div>
              <div className="text-[11px] uppercase tracking-wider text-stone-500">{user.role}</div>
            </div>
            <button
              type="button"
              onClick={handleSignOut}
              className="inline-flex items-center gap-1.5 rounded-lg border border-stone-300 bg-white px-3 py-1.5 text-xs font-medium text-stone-700 hover:bg-stone-50"
            >
              <LogOut className="h-3.5 w-3.5" />
              Sign Out
            </button>
          </div>
        </div>
      </header>

      <main className="mx-auto w-full max-w-7xl flex-1 px-4 py-6 sm:px-6">
        {children({
          user,
          orgSettings,
          refreshSettings: async () => {
            const updated = await api.getSettings();
            setOrgSettings(updated);
          },
        })}
      </main>
    </div>
  );
}

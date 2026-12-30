"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { ArrowRight, Mail, Phone } from "lucide-react";

import { AppShell } from "@/components/AppShell";
import { api } from "@/lib/api";
import type { PublicBranding } from "@/types";

interface PolicyShellProps {
  children: (ctx: { backHref: string; backLabel: string }) => React.ReactNode;
}

export function PolicyShell({ children }: PolicyShellProps) {
  const [status, setStatus] = useState<"checking" | "authenticated" | "guest">("checking");
  const [branding, setBranding] = useState<PublicBranding>({
    organization_name: "Vedic Marg",
    organization_name_hi: "वैदिक मार्ग",
    tagline: "Kundli Generation & Archive Portal",
    primary_color: "#701414",
    secondary_color: "#F4C542",
    accent_color: "#FFF4E4",
    has_logo: false,
    logo_shape: "square",
  });

  useEffect(() => {
    let active = true;

    api
      .getPublicBranding()
      .then((data) => {
        if (active) setBranding(data);
      })
      .catch(() => {});

    api
      .me()
      .then(() => {
        if (active) setStatus("authenticated");
      })
      .catch(() => {
        if (active) setStatus("guest");
      });

    return () => {
      active = false;
    };
  }, []);

  if (status === "checking") {
    return (
      <div className="flex min-h-screen items-center justify-center bg-[#FDFBF5]">
        <div className="rounded-xl border border-[#E5B95C]/50 bg-white px-6 py-4 text-sm text-stone-600 shadow-sm">
          Loading policy...
        </div>
      </div>
    );
  }

  if (status === "authenticated") {
    return (
      <AppShell>
        {() => children({ backHref: "/dashboard", backLabel: "Back to Dashboard" })}
      </AppShell>
    );
  }

  const logoSrc = branding.has_logo
    ? `/api/settings/logo?t=${encodeURIComponent(branding.updated_at || "1")}`
    : "/images/vjsp-logo.png?v=2";

  return (
    <div
      className="flex min-h-screen flex-col text-stone-900"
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

        <div className="relative z-10 mx-auto flex w-full max-w-[1400px] items-center justify-between gap-3 px-4 py-2 sm:px-6 lg:px-8">
          <Link href="/" className="group flex min-w-0 items-center gap-3">
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img
              src={logoSrc}
              alt={branding.organization_name}
              className={`h-10 w-10 shrink-0 drop-shadow-[0_2px_6px_rgba(0,0,0,0.45)] transition-transform group-hover:scale-105 sm:h-11 sm:w-11 ${
                branding.logo_shape === "square"
                  ? "rounded-lg bg-white/95 object-cover"
                  : "rounded-full object-contain"
              }`}
            />
            <div className="min-w-0">
              <span className="block truncate text-sm font-semibold tracking-tight text-white sm:text-base">
                {branding.organization_name}
              </span>
              <span className="block truncate text-[10px] text-amber-200/80 sm:text-[11px]">
                {branding.tagline || "Kundli Generation & Archive Portal"}
              </span>
            </div>
          </Link>

          <div className="flex shrink-0 items-center gap-2">
            <Link
              href="/login"
              className="rounded-lg border border-amber-200/45 bg-white/5 px-3.5 py-1.5 text-xs font-semibold text-amber-50 transition hover:border-amber-200/80 hover:bg-white/15 sm:text-sm"
            >
              Sign In
            </Link>
            <Link
              href="/login?mode=register"
              className="inline-flex items-center gap-1 rounded-lg bg-[#F3D37A] px-3.5 py-1.5 text-xs font-bold text-[#3B0D11] shadow-sm transition hover:bg-[#F8E29D] sm:text-sm"
            >
              Get Started
              <ArrowRight className="h-3.5 w-3.5" />
            </Link>
          </div>
        </div>
      </header>

      <main className="mx-auto w-full max-w-7xl flex-1 px-4 py-2 sm:px-6">
        {children({ backHref: "/", backLabel: "Back to Home" })}
      </main>

      <footer className="relative mt-auto overflow-x-clip text-amber-50">
        <div className="pointer-events-none absolute inset-0 z-0" aria-hidden="true">
          <svg className="h-full w-full" viewBox="0 0 1440 160" preserveAspectRatio="none">
            <defs>
              <linearGradient id="policy-footer-bg" x1="0%" y1="0%" x2="100%" y2="0%">
                <stop offset="0%" stopColor="#3D090D" />
                <stop offset="30%" stopColor="#581015" />
                <stop offset="50%" stopColor="#65151B" />
                <stop offset="70%" stopColor="#581015" />
                <stop offset="100%" stopColor="#3D090D" />
              </linearGradient>
            </defs>
            <path d="M0,18 Q720,-2 1440,18 L1440,160 L0,160 Z" fill="url(#policy-footer-bg)" />
            <path
              d="M0,18 Q720,-2 1440,18"
              fill="none"
              stroke="#E5B95C"
              strokeWidth="2.5"
              strokeOpacity="0.9"
            />
          </svg>
        </div>

        {/* eslint-disable-next-line @next/next/no-img-element */}
        <img
          src="/images/footer-temple.png"
          alt=""
          aria-hidden="true"
          className="pointer-events-none absolute bottom-0 left-0 z-10 hidden h-[62px] w-auto select-none md:block lg:h-[68px]"
        />

        <div className="relative z-20 mx-auto max-w-[1400px] px-4 pt-4 pb-2 md:px-6 md:pt-3 md:pb-1.5 lg:px-8">
          <div className="flex flex-col items-center justify-between gap-2.5 text-xs md:flex-row md:items-center md:gap-4 md:pl-44 lg:pl-52">
            <div className="flex flex-col items-center gap-1 text-center md:items-start md:text-left">
              <div className="font-semibold text-[#F3D37A]">
                Developed by Fourise Software Solutions Pvt. Ltd.
              </div>
              <div className="flex flex-wrap items-center justify-center gap-x-3 gap-y-1 text-[11px] text-amber-100/90 md:justify-start">
                <a
                  href="mailto:info@fouriseindia.com"
                  className="inline-flex items-center gap-1.5 whitespace-nowrap transition hover:text-[#F3D37A]"
                >
                  <Mail className="h-3.5 w-3.5 shrink-0 text-[#E5B95C]" />
                  <span>info@fouriseindia.com</span>
                </a>
                <span className="text-[#E5B95C]/45" aria-hidden="true">
                  |
                </span>
                <span className="inline-flex items-center gap-1.5 whitespace-nowrap">
                  <Phone className="h-3.5 w-3.5 shrink-0 text-[#E5B95C]" />
                  <a href="tel:02045093482" className="transition hover:text-[#F3D37A]">
                    020-45093482
                  </a>
                  <span className="text-[#E5B95C]/60">/</span>
                  <a href="tel:+919527605805" className="transition hover:text-[#F3D37A]">
                    9527605805
                  </a>
                </span>
              </div>
            </div>

            <div className="flex w-full flex-wrap items-center justify-center gap-x-3 gap-y-1 text-[11px] text-amber-100/90 md:w-auto md:justify-end md:whitespace-nowrap">
              <Link href="/privacy" className="transition hover:text-[#F3D37A]">
                Privacy Policy
              </Link>
              <span className="text-[#E5B95C]/45" aria-hidden="true">
                |
              </span>
              <Link href="/terms" className="transition hover:text-[#F3D37A]">
                Terms &amp; Conditions
              </Link>
              <span className="text-[#E5B95C]/45" aria-hidden="true">
                |
              </span>
              <Link href="/refund-policy" className="transition hover:text-[#F3D37A]">
                Refund &amp; Cancellation Policy
              </Link>
            </div>
          </div>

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
  );
}

"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import {
  ArrowRight,
  BookMarked,
  Building2,
  CheckCircle2,
  Compass,
  Download,
  FileText,
  Globe2,
  LayoutDashboard,
  Mail,
  Menu,
  Phone,
  ShieldCheck,
  Sparkles,
  UserPlus,
  X,
} from "lucide-react";
import { api } from "@/lib/api";
import { REPORT_LANGUAGES } from "@/lib/languages";
import type { PublicBranding } from "@/types";

function GoldLotus({ className }: { className?: string }) {
  return (
    <svg className={className} viewBox="0 0 84 44" fill="none" aria-hidden="true">
      <path
        d="M42 4 C47 15 47 26 42 35 C37 26 37 15 42 4 Z"
        fill="#F4C542"
        stroke="#B87614"
        strokeWidth="1.1"
      />
      <path
        d="M42 35 C32 30 25 21 24 11 C33 15 39 24 42 35 Z"
        fill="#F9D876"
        stroke="#B87614"
        strokeWidth="1.1"
      />
      <path
        d="M42 35 C52 30 59 21 60 11 C51 15 45 24 42 35 Z"
        fill="#F9D876"
        stroke="#B87614"
        strokeWidth="1.1"
      />
      <path
        d="M42 36 C28 34 18 28 11 19 C22 19 32 25 42 36 Z"
        fill="#E99A18"
        fillOpacity="0.92"
        stroke="#B87614"
        strokeWidth="1.1"
      />
      <path
        d="M42 36 C56 34 66 28 73 19 C62 19 52 25 42 36 Z"
        fill="#E99A18"
        fillOpacity="0.92"
        stroke="#B87614"
        strokeWidth="1.1"
      />
      <path d="M26 39 Q42 42 58 39" stroke="#E99A18" strokeWidth="1.5" strokeLinecap="round" />
    </svg>
  );
}

const FEATURES = [
  {
    icon: Compass,
    title: "Deterministic Ephemeris Engine",
    description:
      "Planetary longitudes, Lagna, and Nakshatra positions computed accurately using JPL DE421 ephemeris data and configurable Ayanamsha conventions.",
  },
  {
    icon: Sparkles,
    title: "Complete Charts & Vimshottari Dasha",
    description:
      "Generates Lagna and Navamsha Kundli diagrams, planetary degree tables, Panchang elements, and multi-level Mahadasha & Antardasha timelines.",
  },
  {
    icon: FileText,
    title: "Print-Ready Branded A4 PDFs",
    description:
      "Produces multi-page A4 Kundli PDFs customized with your institution name, circular or square logo, tagline, and contact details.",
  },
  {
    icon: Globe2,
    title: "12 Indian Languages Supported",
    description:
      "Generate Kundli reports with native typography and astrological terminology in Hindi, English, Sanskrit, Marathi, Gujarati, Bengali, Tamil, and more.",
  },
  {
    icon: BookMarked,
    title: "Searchable Kundli Archive",
    description:
      "Save client charts securely, search or rename archived Kundlis in seconds, re-download PDFs anytime, or share directly via WhatsApp.",
  },
  {
    icon: Building2,
    title: "Personal & Organization Modes",
    description:
      "Tailored workflows for individual seekers, practicing Jyotishacharyas, and multi-staff institutions with session security built in.",
  },
];

const WORKFLOW_STEPS = [
  {
    step: "01",
    title: "Enter Birth Details",
    description:
      "Provide name, gender, exact or approximate birth date and time, and pick any city worldwide with automatic latitude, longitude, and timezone lookup.",
  },
  {
    step: "02",
    title: "Select Language & Preview",
    description:
      "Choose from 12 supported Indian scripts and review the full A4 Kundli PDF directly inside the workspace before saving.",
  },
  {
    step: "03",
    title: "Save, Download & Share",
    description:
      "Archive the Kundli to your cloud record library, download the high-resolution PDF, or share with clients in one click.",
  },
];

const PLAN_TIERS = [
  {
    badge: "Free",
    name: "Starter Access",
    subtitle: "Explore digital Vedic Kundli generation",
    points: [
      "Create an instant personal account",
      "Generate Lagna & Navamsha charts",
      "Preview & download A4 Kundli PDFs",
    ],
    cta: "Start Free",
    href: "/login?mode=register",
    highlighted: false,
  },
  {
    badge: "Basic",
    name: "Personal Practitioner",
    subtitle: "Ideal for regular astrologers and family archives",
    points: [
      "Higher monthly & yearly Kundli limits",
      "All 12 Indian report languages",
      "Cloud archive search & WhatsApp share",
    ],
    cta: "Register & View Plans",
    href: "/login?mode=register",
    highlighted: false,
  },
  {
    badge: "Premium",
    name: "Organization & Sansthan",
    subtitle: "Full institution branding on portal & PDF reports",
    points: [
      "Custom Sansthan logo, Hindi & English titles",
      "Maximum Kundli generation & archive capacity",
      "Configurable Ayanamsha & calculation profiles",
    ],
    cta: "Get Started",
    href: "/login?mode=register",
    highlighted: true,
  },
];

export function LandingPage() {
  const [branding, setBranding] = useState<PublicBranding>({
    organization_name: "Vedic Jyotish Sansthan Prayagraj",
    organization_name_hi: "वैदिक ज्योतिष संस्थान प्रयागराज",
    tagline: "Kundli Generation & Archive Portal",
    primary_color: "#701414",
    secondary_color: "#F4C542",
    accent_color: "#FFF4E4",
    has_logo: false,
    logo_shape: "circle",
  });
  const [isAuthenticated, setIsAuthenticated] = useState(false);
  const [mobileNavOpen, setMobileNavOpen] = useState(false);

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
        if (active) setIsAuthenticated(true);
      })
      .catch(() => {});

    return () => {
      active = false;
    };
  }, []);

  const logoSrc = branding.has_logo
    ? `/api/settings/logo?t=${encodeURIComponent(branding.updated_at || "1")}`
    : "/images/vjsp-logo.png?v=2";

  const isDefaultOrg =
    branding.organization_name.trim().toLowerCase() === "vedic jyotish sansthan prayagraj";
  const hindiOrgName = isDefaultOrg
    ? "वैदिक ज्योतिष संस्थान प्रयागराज"
    : branding.organization_name_hi?.trim() || "";

  return (
    <div
      className="relative isolate flex min-h-screen flex-col text-stone-900"
      style={{
        fontFamily: "var(--font-inter), ui-sans-serif, system-ui, sans-serif",
      }}
    >
      {/* Stationary fixed cream + Vedic temple & zodiac backdrop */}
      <div
        className="pointer-events-none fixed inset-0 -z-30"
        style={{
          background:
            "radial-gradient(ellipse at center, #FFFCF5 0%, #FFF4DF 55%, #F7DFB6 100%)",
        }}
        aria-hidden="true"
      />
      <div
        className="pointer-events-none fixed inset-0 -z-20 bg-cover bg-center bg-no-repeat opacity-65"
        style={{ backgroundImage: 'url("/images/vedic-login-background.jpg?v=2")' }}
        aria-hidden="true"
      />
      <div
        className="pointer-events-none fixed inset-0 -z-10 bg-gradient-to-b from-[#FFFDF8]/30 via-[#FFF8EA]/25 to-[#FAF1DD]/45"
        aria-hidden="true"
      />
      {/* Top Maroon & Gold Navigation Bar */}
      <header
        className="sticky top-0 z-40 overflow-hidden border-b-2 border-[#E5B95C]/90 text-white shadow-sm"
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
          className="pointer-events-none absolute left-0 top-0 h-14 w-auto opacity-75 sm:h-16"
        />
        {/* eslint-disable-next-line @next/next/no-img-element */}
        <img
          src="/images/corner-mandala.png"
          alt=""
          aria-hidden="true"
          className="pointer-events-none absolute right-0 top-0 h-14 w-auto -scale-x-100 opacity-75 sm:h-16"
        />

        <div className="relative z-10 mx-auto flex w-full max-w-[1360px] items-center justify-between gap-4 px-4 py-2 sm:px-6 lg:px-8">
          <Link href="/" className="group flex min-w-0 items-center gap-3">
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img
              src={logoSrc}
              alt={branding.organization_name}
              className={`h-11 w-11 shrink-0 drop-shadow-[0_2px_6px_rgba(0,0,0,0.45)] transition-transform group-hover:scale-105 sm:h-12 sm:w-12 ${
                branding.logo_shape === "square"
                  ? "rounded-lg bg-white/95 object-cover"
                  : "rounded-full object-contain"
              }`}
            />
            <div className="min-w-0">
              <span className="block truncate text-sm font-semibold tracking-tight text-white sm:text-base">
                {branding.organization_name}
              </span>
              <span className="block truncate text-[11px] text-amber-200/85">
                {branding.tagline || "Kundli Generation & Archive Portal"}
              </span>
            </div>
          </Link>

          <nav className="hidden items-center gap-6 text-sm font-medium text-amber-50/90 lg:flex" aria-label="Landing sections">
            <a href="#features" className="transition hover:text-[#F3D37A]">
              Features
            </a>
            <a href="#languages" className="transition hover:text-[#F3D37A]">
              12 Languages
            </a>
            <a href="#workflow" className="transition hover:text-[#F3D37A]">
              How It Works
            </a>
            <a href="#tiers" className="transition hover:text-[#F3D37A]">
              Plans
            </a>
          </nav>

          <div className="hidden items-center gap-2.5 lg:flex">
            {isAuthenticated ? (
              <Link
                href="/dashboard"
                className="inline-flex items-center gap-2 rounded-xl bg-[#F3D37A] px-4 py-2 text-sm font-bold text-[#3B0D11] shadow-sm transition hover:bg-[#F8E29D]"
              >
                <LayoutDashboard className="h-4 w-4" />
                Open Dashboard
              </Link>
            ) : (
              <>
                <Link
                  href="/login"
                  className="inline-flex items-center rounded-xl border border-amber-200/45 bg-white/5 px-4 py-2 text-sm font-semibold text-amber-50 transition hover:border-amber-200/80 hover:bg-white/15"
                >
                  Sign In
                </Link>
                <Link
                  href="/login?mode=register"
                  className="inline-flex items-center gap-1.5 rounded-xl bg-[#F3D37A] px-4 py-2 text-sm font-bold text-[#3B0D11] shadow-sm transition hover:bg-[#F8E29D]"
                >
                  Get Started
                  <ArrowRight className="h-4 w-4" />
                </Link>
              </>
            )}
          </div>

          <button
            type="button"
            onClick={() => setMobileNavOpen((prev) => !prev)}
            aria-label={mobileNavOpen ? "Close menu" : "Open menu"}
            aria-expanded={mobileNavOpen}
            className="inline-flex items-center justify-center rounded-lg border border-[#E5B95C] bg-[#F3D37A] p-2 text-[#3B0D11] lg:hidden"
          >
            {mobileNavOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
          </button>
        </div>

        {mobileNavOpen && (
          <div className="relative z-10 mx-4 mb-3 rounded-2xl border border-amber-200/25 bg-[#3B080C]/95 p-3 shadow-lg backdrop-blur-md lg:hidden">
            <nav className="flex flex-col gap-1 text-sm font-medium text-amber-50">
              <a
                href="#features"
                onClick={() => setMobileNavOpen(false)}
                className="rounded-lg px-3 py-2 hover:bg-white/10"
              >
                Features
              </a>
              <a
                href="#languages"
                onClick={() => setMobileNavOpen(false)}
                className="rounded-lg px-3 py-2 hover:bg-white/10"
              >
                12 Languages
              </a>
              <a
                href="#workflow"
                onClick={() => setMobileNavOpen(false)}
                className="rounded-lg px-3 py-2 hover:bg-white/10"
              >
                How It Works
              </a>
              <a
                href="#tiers"
                onClick={() => setMobileNavOpen(false)}
                className="rounded-lg px-3 py-2 hover:bg-white/10"
              >
                Plans
              </a>
            </nav>
            <div className="mt-2.5 grid grid-cols-2 gap-2 border-t border-amber-200/15 pt-2.5">
              {isAuthenticated ? (
                <Link
                  href="/dashboard"
                  className="col-span-2 inline-flex items-center justify-center gap-2 rounded-xl bg-[#F3D37A] px-4 py-2.5 text-sm font-bold text-[#3B0D11]"
                >
                  <LayoutDashboard className="h-4 w-4" />
                  Open Dashboard
                </Link>
              ) : (
                <>
                  <Link
                    href="/login"
                    className="inline-flex items-center justify-center rounded-xl border border-amber-200/45 bg-white/10 px-3 py-2 text-sm font-semibold text-white"
                  >
                    Sign In
                  </Link>
                  <Link
                    href="/login?mode=register"
                    className="inline-flex items-center justify-center gap-1 rounded-xl bg-[#F3D37A] px-3 py-2 text-sm font-bold text-[#3B0D11]"
                  >
                    Register
                    <ArrowRight className="h-4 w-4" />
                  </Link>
                </>
              )}
            </div>
          </div>
        )}
      </header>

      <main className="flex-1">
        {/* Hero Section */}
        <section className="relative border-b border-[#E5B95C]/45">

          <div className="mx-auto grid max-w-[1360px] grid-cols-1 items-center gap-10 px-4 py-12 sm:px-6 sm:py-16 lg:grid-cols-12 lg:gap-12 lg:px-8 lg:py-20">
            {/* Left Copy + CTAs */}
            <div className="space-y-6 lg:col-span-7">
              <div className="inline-flex items-center gap-3 rounded-full border border-[#E5B95C]/70 bg-white/55 px-4 py-1.5 shadow-xs backdrop-blur-md">
                {/* eslint-disable-next-line @next/next/no-img-element */}
                <img
                  src="/images/zodiac-logo.png"
                  alt=""
                  aria-hidden="true"
                  className="h-6 w-6 rounded-full object-contain"
                />
                <span className="text-xs font-semibold tracking-wide text-[#701414] sm:text-sm">
                  {hindiOrgName || branding.organization_name}
                </span>
              </div>

              <div className="space-y-3">
                <h1
                  className="text-3xl font-bold leading-tight tracking-tight text-[#480D0D] sm:text-4xl lg:text-[46px] lg:leading-[1.14]"
                  style={{ fontFamily: "var(--font-cinzel), Georgia, serif" }}
                >
                  Authentic Vedic Kundli Studio for Jyotish Scholars &amp; Institutions
                </h1>
                <p className="max-w-2xl text-base leading-relaxed text-stone-700 sm:text-lg">
                  Calculate Lagna, Navamsha, Planetary Degrees, Panchang, and Vimshottari Dasha
                  with precision ephemeris math—and export print-ready branded A4 PDFs in 12 Indian
                  languages.
                </p>
              </div>

              <div className="flex flex-wrap items-center gap-3.5 pt-1">
                {isAuthenticated ? (
                  <Link
                    href="/dashboard"
                    className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-[#5F1218] via-[#7A1820] to-[#5F1218] px-6 py-3.5 text-sm font-bold text-white shadow-md transition hover:brightness-110 sm:text-base"
                  >
                    <LayoutDashboard className="h-4 w-4 text-[#F3D37A]" />
                    Go to Kundli Workspace
                    <ArrowRight className="h-4 w-4" />
                  </Link>
                ) : (
                  <>
                    <Link
                      href="/login?mode=register"
                      className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-[#5F1218] via-[#7A1820] to-[#5F1218] px-6 py-3.5 text-sm font-bold text-white shadow-md transition hover:brightness-110 sm:text-base"
                    >
                      <UserPlus className="h-4 w-4 text-[#F3D37A]" />
                      Create Free Account
                      <ArrowRight className="h-4 w-4" />
                    </Link>
                    <Link
                      href="/login"
                      className="inline-flex items-center gap-2 rounded-xl border-[1.5px] border-[#C58F28] bg-white/55 px-6 py-3.5 text-sm font-bold text-[#5F1218] shadow-xs backdrop-blur-md transition hover:bg-white/75 sm:text-base"
                    >
                      Sign In to Portal
                    </Link>
                  </>
                )}
              </div>

              <div className="grid grid-cols-2 gap-3 pt-2 text-xs font-medium text-[#5F1218] sm:flex sm:flex-wrap sm:gap-5 sm:text-sm">
                <span className="inline-flex items-center gap-1.5">
                  <CheckCircle2 className="h-4 w-4 shrink-0 text-[#B45309]" />
                  JPL DE421 Ephemeris
                </span>
                <span className="inline-flex items-center gap-1.5">
                  <CheckCircle2 className="h-4 w-4 shrink-0 text-[#B45309]" />
                  12 Native Scripts
                </span>
                <span className="inline-flex items-center gap-1.5">
                  <CheckCircle2 className="h-4 w-4 shrink-0 text-[#B45309]" />
                  Custom Branded A4 PDF
                </span>
                <span className="inline-flex items-center gap-1.5">
                  <CheckCircle2 className="h-4 w-4 shrink-0 text-[#B45309]" />
                  Secure Cloud Archive
                </span>
              </div>
            </div>
          </div>
        </section>

        {/* Core Features */}
        <section id="features" className="mx-auto max-w-[1360px] px-4 py-14 sm:px-6 lg:px-8">
          <div className="mx-auto max-w-2xl text-center">
            <span className="text-xs font-bold uppercase tracking-widest text-[#B45309]">
              Portal Capabilities
            </span>
            <h2
              className="mt-2 text-2xl font-bold text-[#480D0D] sm:text-3xl"
              style={{ fontFamily: "var(--font-cinzel), Georgia, serif" }}
            >
              Everything Needed for Sacred &amp; Professional Kundli Work
            </h2>
            <p className="mt-2 text-sm leading-relaxed text-stone-600 sm:text-base">
              Built for accuracy, clean visual typography, and effortless archive delivery.
            </p>
          </div>

          <div className="mt-10 grid grid-cols-1 gap-5 md:grid-cols-2 lg:grid-cols-3">
            {FEATURES.map((feature) => {
              const Icon = feature.icon;
              return (
                <article
                  key={feature.title}
                  className="rounded-2xl border border-[#E5B95C]/55 bg-white/55 p-6 shadow-xs backdrop-blur-md transition hover:-translate-y-0.5 hover:border-[#C58F28] hover:bg-white/75 hover:shadow-md"
                >
                  <div className="flex h-11 w-11 items-center justify-center rounded-xl border border-[#E5B95C]/60 bg-[#FAF4E4]/75 text-[#701414]">
                    <Icon className="h-5 w-5" />
                  </div>
                  <h3 className="mt-4 text-base font-bold text-[#480D0D]">{feature.title}</h3>
                  <p className="mt-2 text-sm leading-relaxed text-stone-600">
                    {feature.description}
                  </p>
                </article>
              );
            })}
          </div>
        </section>

        {/* 12 Languages Section */}
        <section
          id="languages"
          className="border-y border-[#E5B95C]/45 bg-[#FAF3E2]/45 py-14 backdrop-blur-[2px]"
        >
          <div className="mx-auto max-w-[1360px] px-4 sm:px-6 lg:px-8">
            <div className="mx-auto max-w-2xl text-center">
              <span className="text-xs font-bold uppercase tracking-widest text-[#B45309]">
                Multilingual Kundli PDFs
              </span>
              <h2
                className="mt-2 text-2xl font-bold text-[#480D0D] sm:text-3xl"
                style={{ fontFamily: "var(--font-cinzel), Georgia, serif" }}
              >
                Generate Reports in 12 Indian Languages
              </h2>
              <p className="mt-2 text-sm text-stone-600 sm:text-base">
                Every planetary table, chart label, and Panchang heading renders natively in your
                preferred script.
              </p>
            </div>

            <div className="mt-8 grid grid-cols-2 gap-3 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-6">
              {REPORT_LANGUAGES.map((lang) => (
                <div
                  key={lang.code}
                  className="rounded-xl border border-[#E5B95C]/55 bg-white/55 px-4 py-3.5 text-center shadow-xs backdrop-blur-md transition hover:border-[#701414]/45 hover:bg-white/75"
                >
                  <div className="text-lg font-bold text-[#5F1218]">{lang.nativeName}</div>
                  <div className="mt-0.5 text-xs font-medium text-stone-500">{lang.name}</div>
                </div>
              ))}
            </div>
          </div>
        </section>

        {/* 3-Step Workflow */}
        <section id="workflow" className="mx-auto max-w-[1360px] px-4 py-14 sm:px-6 lg:px-8">
          <div className="mx-auto max-w-2xl text-center">
            <span className="text-xs font-bold uppercase tracking-widest text-[#B45309]">
              Simple 3-Step Flow
            </span>
            <h2
              className="mt-2 text-2xl font-bold text-[#480D0D] sm:text-3xl"
              style={{ fontFamily: "var(--font-cinzel), Georgia, serif" }}
            >
              From Birth Details to Branded PDF in Seconds
            </h2>
          </div>

          <div className="mt-10 grid grid-cols-1 gap-5 md:grid-cols-3">
            {WORKFLOW_STEPS.map((item) => (
              <div
                key={item.step}
                className="relative rounded-2xl border border-[#E5B95C]/55 bg-white/55 p-6 shadow-xs backdrop-blur-md"
              >
                <span
                  className="inline-flex h-9 w-9 items-center justify-center rounded-lg bg-[#5F1218] text-xs font-bold text-[#F3D37A]"
                  aria-hidden="true"
                >
                  {item.step}
                </span>
                <h3 className="mt-4 text-base font-bold text-[#480D0D]">{item.title}</h3>
                <p className="mt-2 text-sm leading-relaxed text-stone-600">{item.description}</p>
              </div>
            ))}
          </div>
        </section>

        {/* Plan Overview */}
        <section
          id="tiers"
          className="border-t border-[#E5B95C]/45 bg-[#FAF4E4]/45 py-14 backdrop-blur-[2px]"
        >
          <div className="mx-auto max-w-[1360px] px-4 sm:px-6 lg:px-8">
            <div className="mx-auto max-w-2xl text-center">
              <span className="text-xs font-bold uppercase tracking-widest text-[#B45309]">
                Flexible Access
              </span>
              <h2
                className="mt-2 text-2xl font-bold text-[#480D0D] sm:text-3xl"
                style={{ fontFamily: "var(--font-cinzel), Georgia, serif" }}
              >
                Choose a Plan That Fits Your Practice
              </h2>
              <p className="mt-2 text-sm text-stone-600 sm:text-base">
                Start free today and view live monthly or yearly limits inside the portal after
                sign-in.
              </p>
            </div>

            <div className="mt-10 grid grid-cols-1 gap-6 md:grid-cols-3">
              {PLAN_TIERS.map((tier) => (
                <div
                  key={tier.badge}
                  className={`flex flex-col justify-between rounded-2xl p-6 shadow-sm backdrop-blur-md ${
                    tier.highlighted
                      ? "border-2 border-[#C58F28] bg-gradient-to-b from-[#5F1218]/95 to-[#430A0E]/95 text-white"
                      : "border border-[#E5B95C]/60 bg-white/55 text-stone-800"
                  }`}
                >
                  <div>
                    <span
                      className={`inline-block rounded-full px-3 py-0.5 text-xs font-bold uppercase tracking-wider ${
                        tier.highlighted
                          ? "bg-[#F3D37A] text-[#3B0D11]"
                          : "border border-[#E5B95C]/60 bg-[#FAF4E4] text-[#701414]"
                      }`}
                    >
                      {tier.badge}
                    </span>
                    <h3
                      className={`mt-3 text-lg font-bold ${
                        tier.highlighted ? "text-[#F3D37A]" : "text-[#480D0D]"
                      }`}
                    >
                      {tier.name}
                    </h3>
                    <p
                      className={`mt-1 text-xs sm:text-sm ${
                        tier.highlighted ? "text-amber-100/85" : "text-stone-600"
                      }`}
                    >
                      {tier.subtitle}
                    </p>

                    <ul className="mt-5 space-y-2.5 text-sm">
                      {tier.points.map((point) => (
                        <li key={point} className="flex items-start gap-2">
                          <CheckCircle2
                            className={`mt-0.5 h-4 w-4 shrink-0 ${
                              tier.highlighted ? "text-[#F3D37A]" : "text-[#B45309]"
                            }`}
                          />
                          <span>{point}</span>
                        </li>
                      ))}
                    </ul>
                  </div>

                  <Link
                    href={tier.href}
                    className={`mt-6 inline-flex w-full items-center justify-center gap-2 rounded-xl px-4 py-2.5 text-sm font-bold transition ${
                      tier.highlighted
                        ? "bg-[#F3D37A] text-[#3B0D11] hover:bg-[#F8E29D]"
                        : "bg-[#5F1218] text-white hover:bg-[#430A0E]"
                    }`}
                  >
                    {tier.cta}
                    <ArrowRight className="h-4 w-4" />
                  </Link>
                </div>
              ))}
            </div>
          </div>
        </section>

        {/* Bottom Call-to-Action Card */}
        <section className="mx-auto max-w-[1360px] px-4 py-12 sm:px-6 lg:px-8">
          <div className="relative overflow-hidden rounded-3xl border-[1.5px] border-[#E5B95C]/80 bg-white/55 px-6 py-10 text-center shadow-sm backdrop-blur-xl sm:px-10">
            <div className="mx-auto mb-3 flex max-w-xs items-center justify-center gap-3" aria-hidden="true">
              <div className="h-px flex-1 bg-gradient-to-r from-transparent to-[#E99A18]/75" />
              <GoldLotus className="h-5 w-10 shrink-0" />
              <div className="h-px flex-1 bg-gradient-to-l from-transparent to-[#E99A18]/75" />
            </div>

            <h2
              className="text-2xl font-bold text-[#480D0D] sm:text-3xl"
              style={{ fontFamily: "var(--font-cinzel), Georgia, serif" }}
            >
              Ready to Generate Your First Kundli?
            </h2>
            <p className="mx-auto mt-2 max-w-xl text-sm text-stone-600 sm:text-base">
              Sign in with your account or register in seconds to access the Kundli Generation
              &amp; Archive Studio.
            </p>

            <div className="mt-6 flex flex-wrap items-center justify-center gap-3">
              <Link
                href={isAuthenticated ? "/dashboard" : "/login?mode=register"}
                className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-[#5F1218] via-[#7A1820] to-[#5F1218] px-6 py-3 text-sm font-bold text-white shadow-md transition hover:brightness-110"
              >
                <Download className="h-4 w-4 text-[#F3D37A]" />
                {isAuthenticated ? "Open Dashboard" : "Get Started Free"}
                <ArrowRight className="h-4 w-4" />
              </Link>
              {!isAuthenticated && (
                <Link
                  href="/login"
                  className="inline-flex items-center gap-2 rounded-xl border border-[#C58F28] bg-white/60 px-6 py-3 text-sm font-bold text-[#5F1218] backdrop-blur-sm transition hover:bg-white/80"
                >
                  <ShieldCheck className="h-4 w-4 text-[#B45309]" />
                  Authorized Sign In
                </Link>
              )}
            </div>
          </div>
        </section>
      </main>

      {/* Arched Maroon & Gold Footer */}
      <footer className="relative mt-auto overflow-x-clip text-amber-50">
        <div className="pointer-events-none absolute inset-0 z-0" aria-hidden="true">
          <svg className="h-full w-full" viewBox="0 0 1440 160" preserveAspectRatio="none">
            <defs>
              <linearGradient id="landing-footer-bg" x1="0%" y1="0%" x2="100%" y2="0%">
                <stop offset="0%" stopColor="#3D090D" />
                <stop offset="30%" stopColor="#581015" />
                <stop offset="50%" stopColor="#65151B" />
                <stop offset="70%" stopColor="#581015" />
                <stop offset="100%" stopColor="#3D090D" />
              </linearGradient>
            </defs>
            <path d="M0,18 Q720,-2 1440,18 L1440,160 L0,160 Z" fill="url(#landing-footer-bg)" />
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

        <div className="relative z-20 mx-auto max-w-[1360px] px-4 pt-5 pb-3 sm:px-6 lg:px-8">
          <div className="flex flex-col items-center justify-between gap-2.5 text-xs md:flex-row md:items-center md:pl-48 lg:pl-56">
            <div className="text-center font-semibold text-[#F3D37A] md:text-left">
              Developed by Fourise Software Solutions Pvt. Ltd.
            </div>
            <div className="flex flex-wrap items-center justify-center gap-x-3 gap-y-1 text-[11px] text-amber-100/90 md:justify-end">
              <a
                href="mailto:info@fouriseindia.com"
                className="inline-flex items-center gap-1.5 transition hover:text-[#F3D37A]"
              >
                <Mail className="h-3.5 w-3.5 shrink-0 text-[#E5B95C]" />
                <span>info@fouriseindia.com</span>
              </a>
              <span className="text-[#E5B95C]/45" aria-hidden="true">
                |
              </span>
              <span className="inline-flex items-center gap-1.5">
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
        </div>
      </footer>
    </div>
  );
}

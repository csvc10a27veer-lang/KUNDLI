"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import {
  ArrowRight,
  BookMarked,
  Building2,
  CheckCircle2,
  ChevronDown,
  Compass,
  Download,
  FileText,
  Globe2,
  LayoutDashboard,
  Lock,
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
import type { PlanItem, PublicBranding } from "@/types";

const HERO_QUOTES = [
  {
    headline: "Preserve Every Birth Chart in a Timeless Digital Archive",
    subtext:
      "Customize your Sansthan logo, Hindi & English headings, colors, and calculation rules while keeping every family and client Kundli searchable and secure.",
  },
  {
    headline: "Authentic Vedic Kundli Studio for Jyotish Scholars & Institutions",
    subtext:
      "Calculate Lagna, Navamsha, Planetary Degrees, Panchang, and Vimshottari Dasha with precision ephemeris math—and export print-ready branded A4 PDFs in 12 Indian languages.",
  },
  {
    headline: "Sacred Precision Meets Modern Janam Kundli Publishing",
    subtext:
      "From North-Indian diamond charts to detailed Vimshottari Mahadasha timelines, every chart is computed deterministically and formatted with timeless elegance.",
  },
  {
    headline: "Accurate Planetary Math & Branded Reports in 12 Indian Languages",
    subtext:
      "Generate crisp Devanagari, Gujarati, Bengali, Tamil, Telugu, Kannada, Malayalam, Punjabi, Odia, Marathi, Sanskrit, and English reports in one click.",
  },
];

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
  const [publicPlans, setPublicPlans] = useState<PlanItem[]>([]);
  const [planBilling, setPlanBilling] = useState<"monthly" | "yearly">("monthly");
  const [mobileNavOpen, setMobileNavOpen] = useState(false);
  const [kundliMenuOpen, setKundliMenuOpen] = useState(false);
  const [heroQuoteIdx, setHeroQuoteIdx] = useState(0);
  const [authPromptTarget, setAuthPromptTarget] = useState<{ label: string; href: string } | null>(null);

  useEffect(() => {
    const id = setInterval(() => {
      setHeroQuoteIdx((prev) => (prev + 1) % HERO_QUOTES.length);
    }, 4800);
    return () => clearInterval(id);
  }, []);

  const handleScrollToPlans = (e: React.MouseEvent<HTMLAnchorElement>) => {
    e.preventDefault();
    setMobileNavOpen(false);
    setKundliMenuOpen(false);
    const el = document.getElementById("tiers");
    if (el) {
      el.scrollIntoView({ behavior: "smooth", block: "start" });
    } else {
      window.location.hash = "tiers";
    }
  };

  const handleKundliNavClick = (label: string, href: string) => {
    setKundliMenuOpen(false);
    setMobileNavOpen(false);
    if (isAuthenticated) {
      window.location.href = href;
      return;
    }
    setAuthPromptTarget({ label, href });
  };

  useEffect(() => {
    let active = true;
    api
      .getPublicBranding()
      .then((data) => {
        if (active) setBranding(data);
      })
      .catch(() => { });

    api
      .listPublicPlans()
      .then((list) => {
        if (active) setPublicPlans(list);
      })
      .catch(() => { });

    api
      .me()
      .then(() => {
        if (active) setIsAuthenticated(true);
      })
      .catch(() => { });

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
        className="pointer-events-none fixed inset-0 -z-20 bg-cover bg-center bg-no-repeat"
        style={{ backgroundImage: 'url("/images/landing-bg.jpg?v=6")' }}
        aria-hidden="true"
      />
      <div
        className="pointer-events-none fixed inset-0 -z-10 bg-gradient-to-b from-[#FFFDF8]/15 via-[#FFF8EA]/12 to-[#FAF1DD]/30"
        aria-hidden="true"
      />
      {/* Cream & Gold Curved Header with Centered Lotus Notch */}
      <header className="relative z-40">
        <div
          className="relative z-50 overflow-visible backdrop-blur-md"
          style={{
            background:
              "linear-gradient(180deg, rgba(255, 251, 242, 0.96) 0%, rgba(252, 243, 224, 0.95) 65%, rgba(248, 235, 208, 0.94) 100%)",
          }}
        >
          {/* Left & Right ornate mandala corner filigree */}
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img
            src="/images/corner-mandala.png"
            alt=""
            aria-hidden="true"
            className="pointer-events-none absolute left-0 top-0 h-16 w-auto opacity-75 sm:h-20"
            style={{ filter: "sepia(0.55) hue-rotate(-25deg) saturate(1.7) brightness(0.72)" }}
          />
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img
            src="/images/corner-mandala.png"
            alt=""
            aria-hidden="true"
            className="pointer-events-none absolute right-0 top-0 h-16 w-auto -scale-x-100 opacity-75 sm:h-20"
            style={{ filter: "sepia(0.55) hue-rotate(-25deg) saturate(1.7) brightness(0.72)" }}
          />

          <div className="relative z-50 mx-auto flex w-full max-w-[1360px] items-center justify-between gap-4 px-4 pt-2.5 pb-2 sm:px-6 lg:px-8">
            <Link href="/" className="group flex min-w-0 items-center gap-3">
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img
                src={logoSrc}
                alt={branding.organization_name}
                className={`h-11 w-11 shrink-0 border border-[#D8A84E]/80 bg-white/95 p-0.5 shadow-xs transition-transform group-hover:scale-105 sm:h-12 sm:w-12 ${branding.logo_shape === "square"
                  ? "rounded-xl object-cover"
                  : "rounded-full object-contain"
                  }`}
              />
              <div className="min-w-0">
                <span
                  className="block truncate text-base font-bold tracking-tight text-[#6E1418] sm:text-xl"
                  style={{ fontFamily: "var(--font-cinzel), Georgia, serif" }}
                >
                  {branding.organization_name}
                </span>
                <span className="block truncate text-[11px] font-medium text-[#6B4A35] sm:text-xs">
                  {branding.tagline || "Kundli Generation & Archive Portal"}
                </span>
              </div>
            </Link>

            <nav
              className="hidden items-center gap-3.5 text-sm font-semibold text-[#5F1218] lg:flex"
              aria-label="Landing sections"
            >
              <div className="relative">
                <button
                  type="button"
                  onClick={() => setKundliMenuOpen((prev) => !prev)}
                  aria-expanded={kundliMenuOpen}
                  className="inline-flex items-center gap-1 py-1 transition hover:text-[#8E1C24]"
                >
                  <span>Kundli</span>
                  <ChevronDown
                    className={`h-4 w-4 transition-transform ${kundliMenuOpen ? "rotate-180" : ""}`}
                  />
                </button>
                {kundliMenuOpen && (
                  <div className="absolute left-0 top-full z-50 mt-2 w-48 overflow-hidden rounded-xl border border-[#E5B95C]/80 bg-[#FFFDF7] p-1.5 shadow-xl">
                    <button
                      type="button"
                      onClick={() => handleKundliNavClick("New Kundli", "/dashboard")}
                      className="flex w-full items-center gap-2 rounded-lg px-3 py-2 text-left text-sm font-semibold text-[#5F1218] transition hover:bg-[#FAF1DC]"
                    >
                      <Sparkles className="h-4 w-4 text-[#B45309]" />
                      New Kundli
                    </button>
                    <button
                      type="button"
                      onClick={() => handleKundliNavClick("Saved Kundli", "/saved")}
                      className="flex w-full items-center gap-2 rounded-lg px-3 py-2 text-left text-sm font-semibold text-[#5F1218] transition hover:bg-[#FAF1DC]"
                    >
                      <BookMarked className="h-4 w-4 text-[#B45309]" />
                      Saved Kundli
                    </button>
                  </div>
                )}
              </div>

              <a
                href="#tiers"
                onClick={handleScrollToPlans}
                className="group relative py-1 transition hover:text-[#8E1C24]"
              >
                <span>Plans</span>
                <span
                  className="pointer-events-none absolute right-0 -bottom-0.5 left-0 flex items-center justify-center opacity-0 transition-opacity group-hover:opacity-100"
                  aria-hidden="true"
                >
                  <span className="h-px flex-1 bg-gradient-to-r from-transparent via-[#B87614] to-[#B87614]" />
                  <span className="mx-0.5 h-1.5 w-1.5 rounded-full bg-[#B87614]" />
                  <span className="h-px flex-1 bg-gradient-to-l from-transparent via-[#B87614] to-[#B87614]" />
                </span>
              </a>
            </nav>

            <div className="hidden items-center gap-2.5 lg:flex">
              {isAuthenticated ? (
                <Link
                  href="/dashboard"
                  className="inline-flex items-center gap-2 rounded-full bg-gradient-to-r from-[#5F1218] via-[#751820] to-[#5F1218] px-5 py-2 text-sm font-semibold text-white shadow-sm transition hover:brightness-110"
                >
                  <LayoutDashboard className="h-4 w-4 text-[#F3D37A]" />
                  Open Dashboard
                </Link>
              ) : (
                <>
                  <Link
                    href="/login"
                    className="inline-flex items-center rounded-full border border-[#8C3B2B]/55 bg-[#FFFDF8]/75 px-5 py-2 text-sm font-semibold text-[#5F1218] transition hover:border-[#5F1218] hover:bg-white"
                  >
                    Sign In
                  </Link>
                  <Link
                    href="/login?mode=register"
                    className="inline-flex items-center gap-1.5 rounded-full bg-gradient-to-r from-[#5F1218] via-[#751820] to-[#5F1218] px-5 py-2 text-sm font-semibold text-white shadow-sm transition hover:brightness-110"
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
              className="inline-flex items-center justify-center rounded-lg border border-[#C58F28] bg-[#5F1218] p-2 text-[#F3D37A] shadow-xs lg:hidden"
            >
              {mobileNavOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
            </button>
          </div>

          {mobileNavOpen && (
            <div className="relative z-10 mx-4 mb-3 rounded-2xl border border-[#E5B95C]/70 bg-[#FFFDF7]/95 p-3 shadow-lg backdrop-blur-md lg:hidden">
              <nav className="flex flex-col gap-1 text-sm font-semibold text-[#5F1218]">
                <div className="px-3 pt-1 pb-0.5 text-[11px] font-bold uppercase tracking-wider text-[#B45309]">
                  Kundli
                </div>
                <button
                  type="button"
                  onClick={() => handleKundliNavClick("New Kundli", "/dashboard")}
                  className="flex items-center gap-2 rounded-lg px-3 py-2 text-left hover:bg-[#FAF1DC]"
                >
                  <Sparkles className="h-4 w-4 text-[#B45309]" />
                  New Kundli
                </button>
                <button
                  type="button"
                  onClick={() => handleKundliNavClick("Saved Kundli", "/saved")}
                  className="flex items-center gap-2 rounded-lg px-3 py-2 text-left hover:bg-[#FAF1DC]"
                >
                  <BookMarked className="h-4 w-4 text-[#B45309]" />
                  Saved Kundli
                </button>
                <a
                  href="#tiers"
                  onClick={handleScrollToPlans}
                  className="rounded-lg px-3 py-2 hover:bg-[#FAF1DC]"
                >
                  Plans
                </a>
              </nav>
              <div className="mt-2.5 grid grid-cols-2 gap-2 border-t border-[#E5B95C]/40 pt-2.5">
                {isAuthenticated ? (
                  <Link
                    href="/dashboard"
                    className="col-span-2 inline-flex items-center justify-center gap-2 rounded-full bg-gradient-to-r from-[#5F1218] to-[#751820] px-4 py-2.5 text-sm font-semibold text-white"
                  >
                    <LayoutDashboard className="h-4 w-4 text-[#F3D37A]" />
                    Open Dashboard
                  </Link>
                ) : (
                  <>
                    <Link
                      href="/login"
                      className="inline-flex items-center justify-center rounded-full border border-[#8C3B2B]/55 bg-white px-3 py-2 text-sm font-semibold text-[#5F1218]"
                    >
                      Sign In
                    </Link>
                    <Link
                      href="/login?mode=register"
                      className="inline-flex items-center justify-center gap-1 rounded-full bg-gradient-to-r from-[#5F1218] to-[#751820] px-3 py-2 text-sm font-semibold text-white"
                    >
                      Get Started
                      <ArrowRight className="h-4 w-4" />
                    </Link>
                  </>
                )}
              </div>
            </div>
          )}
        </div>

        {/* Bottom double maroon & gold wave with centered lotus cradle */}
        <div className="pointer-events-none relative h-0 w-full" aria-hidden="true">
          <svg
            className="absolute inset-x-0 top-0 h-7 w-full"
            viewBox="0 0 1440 28"
            preserveAspectRatio="none"
          >
            <path
              d="M0,0 L1440,0 L1440,4 L778,4 C754,4 740,22 720,22 C700,22 686,4 662,4 L0,4 Z"
              fill="#F8EBD0"
              fillOpacity="0.94"
            />
            <path
              d="M0,2 L662,2 C686,2 700,20 720,20 C740,20 754,2 778,2 L1440,2"
              fill="none"
              stroke="#E5B95C"
              strokeWidth="2.5"
            />
            <path
              d="M0,5 L662,5 C685,5 700,23 720,23 C740,23 755,5 778,5 L1440,5"
              fill="none"
              stroke="#6D161D"
              strokeWidth="2"
            />
          </svg>
          <div className="absolute top-0 left-1/2 -translate-x-1/2 -translate-y-[12px]">
            <svg className="h-7 w-14 drop-shadow-xs" viewBox="0 0 64 34" fill="none">
              <path
                d="M32 3 C36 12 36 21 32 28 C28 21 28 12 32 3 Z"
                fill="#F7DF97"
                stroke="#7A1D1F"
                strokeWidth="1.25"
              />
              <path
                d="M32 28 C24 24 19 17 18 9 C25 12 30 19 32 28 Z"
                fill="#FFF4D6"
                stroke="#7A1D1F"
                strokeWidth="1.2"
              />
              <path
                d="M32 28 C40 24 45 17 46 9 C39 12 34 19 32 28 Z"
                fill="#FFF4D6"
                stroke="#7A1D1F"
                strokeWidth="1.2"
              />
              <path
                d="M32 29 C21 27 13 22 9 15 C18 15 26 20 32 29 Z"
                fill="#F3D37A"
                stroke="#7A1D1F"
                strokeWidth="1.15"
              />
              <path
                d="M32 29 C43 27 51 22 55 15 C46 15 38 20 32 29 Z"
                fill="#F3D37A"
                stroke="#7A1D1F"
                strokeWidth="1.15"
              />
              <path d="M21 31 Q32 33 43 31" stroke="#C58F28" strokeWidth="1.3" strokeLinecap="round" />
            </svg>
          </div>
        </div>
      </header>

      <main className="flex-1">
        {/* Hero Section */}
        <section className="relative border-b border-[#E5B95C]/45">

          <div className="mx-auto grid max-w-[1360px] grid-cols-1 items-center gap-10 px-4 py-12 sm:px-6 sm:py-16 lg:grid-cols-12 lg:gap-12 lg:px-8 lg:py-20">
            {/* Left Copy + CTAs balanced between temple and zodiac wheel */}
            <div className="lg:col-span-7 lg:pl-10 xl:pl-16">
              <div className="relative space-y-6">
                <div className="space-y-4">
                  <div className="min-h-[96px] sm:min-h-[108px] lg:min-h-[118px]">
                    <h1
                      key={heroQuoteIdx}
                      className="text-3xl font-bold leading-tight tracking-tight text-[#480D0D] drop-shadow-[0_1px_1px_rgba(255,255,255,0.65)] sm:text-4xl lg:text-[44px] lg:leading-[1.16]"
                      style={{ fontFamily: "var(--font-cinzel), Georgia, serif" }}
                    >
                      {HERO_QUOTES[heroQuoteIdx].headline.split(" ").map((word, wIdx) => (
                        <span
                          key={`${heroQuoteIdx}-${wIdx}-${word}`}
                          className="hero-word-flip mr-[0.28em]"
                          style={{ animationDelay: `${wIdx * 55}ms` }}
                        >
                          {word}
                        </span>
                      ))}
                    </h1>
                  </div>

                  <p
                    key={`sub-${heroQuoteIdx}`}
                    className="max-w-2xl text-base leading-relaxed text-stone-800 drop-shadow-[0_1px_1px_rgba(255,255,255,0.65)] transition-opacity duration-500 sm:text-lg"
                  >
                    {HERO_QUOTES[heroQuoteIdx].subtext}
                  </p>

                  {/* Subtle quote selector dots */}
                  <div className="flex items-center gap-2 pt-0.5" role="tablist" aria-label="Featured quotes">
                    {HERO_QUOTES.map((q, idx) => (
                      <button
                        key={q.headline}
                        type="button"
                        role="tab"
                        aria-selected={idx === heroQuoteIdx}
                        aria-label={`Show quote ${idx + 1}`}
                        onClick={() => setHeroQuoteIdx(idx)}
                        className={`h-2 rounded-full transition-all duration-300 ${idx === heroQuoteIdx
                          ? "w-7 bg-[#5F1218]"
                          : "w-2 bg-[#C9962B]/55 hover:bg-[#C9962B]/85"
                          }`}
                      />
                    ))}
                  </div>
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
                        className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-[#5F1218] via-[#7A1820] to-[#5F1218] px-6 py-3.5 text-sm font-bold text-white shadow-[0_8px_20px_rgba(95,18,24,0.22)] transition hover:brightness-110 sm:text-base"
                      >
                        <UserPlus className="h-4 w-4 text-[#F3D37A]" />
                        Create Free Account
                        <ArrowRight className="h-4 w-4" />
                      </Link>
                      <Link
                        href="/login"
                        className="inline-flex items-center gap-2 rounded-xl border-[1.5px] border-[#C58F28] bg-white/80 px-6 py-3.5 text-sm font-bold text-[#5F1218] shadow-sm transition hover:bg-white sm:text-base"
                      >
                        Sign In to Portal
                      </Link>
                    </>
                  )}
                </div>
              </div>
            </div>
          </div>
        </section>

        {/* Core Features */}
        <section id="features" className="mx-auto max-w-[1360px] px-4 py-14 sm:px-6 lg:px-8">
          <div className="mx-auto max-w-2xl text-center">
            <h2
              className="text-2xl font-bold text-[#480D0D] sm:text-3xl"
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
                Start free today or pick a one-time monthly or yearly plan directly from the portal.
              </p>

              <div
                className="mt-5 inline-flex rounded-xl border border-[#D4A23A]/70 bg-white/80 p-1 shadow-sm"
                role="group"
                aria-label="Plan billing cycle"
              >
                <button
                  type="button"
                  onClick={() => setPlanBilling("monthly")}
                  className={`rounded-lg px-4 py-1.5 text-sm font-semibold transition ${planBilling === "monthly"
                    ? "bg-[#5F1218] text-[#F3D37A] shadow-sm"
                    : "text-stone-700 hover:text-[#480D0D]"
                    }`}
                >
                  Monthly (30 days)
                </button>
                <button
                  type="button"
                  onClick={() => setPlanBilling("yearly")}
                  className={`rounded-lg px-4 py-1.5 text-sm font-semibold transition ${planBilling === "yearly"
                    ? "bg-[#5F1218] text-[#F3D37A] shadow-sm"
                    : "text-stone-700 hover:text-[#480D0D]"
                    }`}
                >
                  Yearly (365 days)
                </button>
              </div>
            </div>

            <div className="mt-10 grid grid-cols-1 gap-6 md:grid-cols-3">
              {publicPlans.length > 0
                ? publicPlans.map((plan) => {
                  const isFree = plan.slug === "free";
                  const badgeLabel =
                    plan.slug === "business"
                      ? "PREMIUM"
                      : plan.slug === "personal"
                        ? "BASIC"
                        : "FREE";
                  const price =
                    planBilling === "yearly" ? plan.yearly_price : plan.monthly_price;
                  const formattedPrice = `₹${Number.isInteger(price) ? price.toLocaleString("en-IN") : price.toFixed(2)
                    }`;
                  const targetHref = isAuthenticated
                    ? "/plans"
                    : `/login?mode=register&next=${encodeURIComponent("/plans")}`;
                  const points = isFree
                    ? [
                      `${plan.free_kundli_limit} free Kundli${plan.free_kundli_limit === 1 ? "" : "s"} included`,
                      plan.per_kundli_price > 0
                        ? `₹${plan.per_kundli_price} per additional Kundli`
                        : "Starter access to Kundli studio",
                      "Multi-language Vedic PDF reports",
                    ]
                    : plan.is_unlimited
                      ? [
                        "Unlimited Kundlis per day",
                        "Unlimited Kundlis per month & year",
                        "Multi-language Vedic PDF reports & archive",
                      ]
                      : [
                        `${plan.kundlis_per_day} Kundlis per day`,
                        `${plan.kundlis_per_month} Kundlis per month`,
                        `${plan.kundlis_per_year} Kundlis per year`,
                      ];

                  return (
                    <div
                      key={plan.id}
                      className="flex flex-col justify-between rounded-2xl border-2 border-[#D4A23A]/80 bg-gradient-to-b from-[#FFFBF0] via-[#FDF3D8] to-[#F7E4B0] p-6 text-stone-800 shadow-[0_8px_24px_rgba(180,120,20,0.12)] backdrop-blur-md"
                    >
                      <div>
                        <span className="inline-block rounded-full border border-[#C9962B]/60 bg-[#F3D37A] px-3 py-0.5 text-xs font-bold uppercase tracking-wider text-[#3B0D11]">
                          {badgeLabel}
                        </span>
                        <h3 className="mt-3 text-lg font-bold text-[#480D0D]">
                          {plan.name}
                        </h3>
                        <div className="mt-2 border-b border-[#D4A23A]/40 pb-3">
                          {isFree ? (
                            <div className="text-3xl font-bold text-[#480D0D]">Free</div>
                          ) : (
                            <div className="flex items-baseline gap-1.5">
                              <span className="text-3xl font-bold text-[#480D0D]">
                                {formattedPrice}
                              </span>
                              <span className="text-xs font-semibold text-stone-700">
                                / {planBilling === "yearly" ? "365 days" : "30 days"}
                              </span>
                            </div>
                          )}
                        </div>

                        <ul className="mt-4 space-y-2.5 text-sm">
                          {points.map((point) => (
                            <li key={point} className="flex items-start gap-2">
                              <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-[#9A6309]" />
                              <span>{point}</span>
                            </li>
                          ))}
                        </ul>
                      </div>

                      <Link
                        href={targetHref}
                        className="mt-6 inline-flex w-full items-center justify-center gap-2 rounded-xl bg-[#5F1218] px-4 py-2.5 text-sm font-bold text-[#F3D37A] transition hover:bg-[#430A0E]"
                      >
                        {isFree
                          ? isAuthenticated
                            ? "Open Dashboard"
                            : "Start Free"
                          : isAuthenticated
                            ? "View & Enroll"
                            : "Sign In to Enroll"}
                        <ArrowRight className="h-4 w-4" />
                      </Link>
                    </div>
                  );
                })
                : PLAN_TIERS.map((tier) => (
                  <div
                    key={tier.badge}
                    className="flex flex-col justify-between rounded-2xl border-2 border-[#D4A23A]/80 bg-gradient-to-b from-[#FFFBF0] via-[#FDF3D8] to-[#F7E4B0] p-6 text-stone-800 shadow-[0_8px_24px_rgba(180,120,20,0.12)] backdrop-blur-md"
                  >
                    <div>
                      <span className="inline-block rounded-full border border-[#C9962B]/60 bg-[#F3D37A] px-3 py-0.5 text-xs font-bold uppercase tracking-wider text-[#3B0D11]">
                        {tier.badge}
                      </span>
                      <h3 className="mt-3 text-lg font-bold text-[#480D0D]">
                        {tier.name}
                      </h3>
                      <p className="mt-1 text-xs text-stone-700 sm:text-sm">
                        {tier.subtitle}
                      </p>

                      <ul className="mt-5 space-y-2.5 text-sm">
                        {tier.points.map((point) => (
                          <li key={point} className="flex items-start gap-2">
                            <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-[#9A6309]" />
                            <span>{point}</span>
                          </li>
                        ))}
                      </ul>
                    </div>

                    <Link
                      href={tier.href}
                      className="mt-6 inline-flex w-full items-center justify-center gap-2 rounded-xl bg-[#5F1218] px-4 py-2.5 text-sm font-bold text-[#F3D37A] transition hover:bg-[#430A0E]"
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

            <div className="flex flex-wrap items-center justify-center gap-x-3 gap-y-1 text-[11px] text-amber-100/90 md:justify-end md:whitespace-nowrap">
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

          {/* Bottom horizontal gold line with diamond accents and centered lotus ornament */}
          <div className="mx-auto mt-1.5 flex max-w-xl items-center justify-center gap-2.5 md:pl-24" aria-hidden="true">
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
      {authPromptTarget && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4 backdrop-blur-sm">
          <div
            role="dialog"
            aria-modal="true"
            className="w-full max-w-sm rounded-2xl border-[1.5px] border-[#D4A23A]/85 bg-[#FFFCF7] p-6 text-center shadow-2xl"
          >
            <div className="mx-auto flex h-11 w-11 items-center justify-center rounded-full bg-[#FAF1DC] text-[#5F1218]">
              <Lock className="h-5 w-5" />
            </div>
            <h3
              className="mt-3 text-lg font-bold text-[#480D0D]"
              style={{ fontFamily: "var(--font-cinzel), Georgia, serif" }}
            >
              Sign In Required
            </h3>
            <p className="mt-1.5 text-sm text-stone-600">
              Please sign in or register first to open{" "}
              <strong className="text-[#480D0D]">{authPromptTarget.label}</strong>.
            </p>
            <div className="mt-5 flex flex-col gap-2.5 sm:flex-row">
              <Link
                href={`/login?next=${encodeURIComponent(authPromptTarget.href)}`}
                className="flex-1 rounded-xl border border-[#8C3B2B]/55 bg-white px-4 py-2.5 text-sm font-semibold text-[#5F1218] transition hover:bg-[#FAF1DC]"
              >
                Sign In
              </Link>
              <Link
                href={`/login?mode=register&next=${encodeURIComponent(authPromptTarget.href)}`}
                className="flex-1 rounded-xl bg-[#5F1218] px-4 py-2.5 text-sm font-semibold text-[#F3D37A] transition hover:bg-[#430A0E]"
              >
                Register
              </Link>
            </div>
            <button
              type="button"
              onClick={() => setAuthPromptTarget(null)}
              className="mt-3 text-xs font-medium text-stone-500 hover:text-stone-700"
            >
              Cancel
            </button>
          </div>
        </div>
      )}
    </div>
  );
}

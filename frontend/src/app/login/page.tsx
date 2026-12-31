"use client";

import Link from "next/link";
import { Suspense, useEffect, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { ArrowLeft, ArrowRight, Eye, EyeOff, Loader2, Lock, Mail, Phone, User, UserPlus } from "lucide-react";
import { api, ApiError } from "@/lib/api";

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

function LoginFormContent() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const reason = searchParams.get("reason");
  const rawNext = searchParams.get("next");
  const safeNext =
    rawNext &&
    rawNext.startsWith("/") &&
    !rawNext.startsWith("//") &&
    !rawNext.includes("://") &&
    !rawNext.includes("\\")
      ? rawNext
      : null;

  // Keep Login/Register locked to the static portal branding (matching the Landing Page)
  const branding = {
    organization_name: "Vedic Marg",
    organization_name_hi: "वैदिक मार्ग",
    tagline: "Kundli Generation & Archive Portal",
    logo_shape: "square" as const,
  };
  const [mode, setMode] = useState<"login" | "register">(
    searchParams.get("mode") === "register" ? "register" : "login"
  );
  const [identifier, setIdentifier] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [regName, setRegName] = useState("");
  const [regEmail, setRegEmail] = useState("");
  const [regMobile, setRegMobile] = useState("");
  const [regPassword, setRegPassword] = useState("");
  const [regConfirmPassword, setRegConfirmPassword] = useState("");
  const [showRegPassword, setShowRegPassword] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const switchMode = (nextMode: "login" | "register") => {
    setMode(nextMode);
    setError(null);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);

    if (mode === "register") {
      if (regName.trim().length < 2) {
        setError("Please enter your full name (at least 2 characters).");
        return;
      }
      const trimmedEmail = regEmail.trim().toLowerCase();
      if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(trimmedEmail)) {
        setError("Please enter a valid email address.");
        return;
      }
      const digitsOnly = regMobile.replace(/\D/g, "");
      const cleanMobile =
        digitsOnly.length === 12 && digitsOnly.startsWith("91")
          ? digitsOnly.slice(2)
          : digitsOnly;
      if (!/^[6-9]\d{9}$/.test(cleanMobile)) {
        setError("Please enter a valid 10-digit Indian mobile number.");
        return;
      }
      if (regPassword.length < 6) {
        setError("Password must be at least 6 characters long.");
        return;
      }
      if (regPassword !== regConfirmPassword) {
        setError("Passwords do not match. Please re-enter them.");
        return;
      }

      setSubmitting(true);
      try {
        await api.register(regName.trim(), trimmedEmail, regPassword, cleanMobile);
        router.replace(safeNext || "/dashboard");
      } catch (err) {
        if (err instanceof ApiError) {
          setError(err.message);
        } else {
          setError("Unable to reach the registration service. Please try again.");
        }
      } finally {
        setSubmitting(false);
      }
      return;
    }

    if (!identifier.trim()) {
      setError("Please enter your username or email address.");
      return;
    }
    if (!password) {
      setError("Please enter your password.");
      return;
    }

    setSubmitting(true);
    try {
      const session = await api.login(identifier.trim(), password);
      if (session.user.role === "admin" && session.user.email.toLowerCase() === "fourise@gmail.com") {
        router.replace(safeNext || "/admin");
      } else {
        router.replace(safeNext || "/dashboard");
      }
    } catch (err) {
      if (err instanceof ApiError) {
        setError(err.message);
      } else {
        setError("Unable to reach the authentication service. Please try again.");
      }
    } finally {
      setSubmitting(false);
    }
  };

  const isDefaultOrg = false;
  const hindiOrgName = branding.organization_name_hi;

  return (
    <div
      className="relative isolate flex min-h-[100dvh] w-full flex-col items-center justify-center overflow-x-hidden px-3 py-4 sm:px-6 sm:py-5"
      style={{
        fontFamily: "var(--font-inter), ui-sans-serif, system-ui, sans-serif",
        background:
          "radial-gradient(ellipse at center, #FFFCF5 0%, #FFF2DC 55%, #F5D7A5 100%)",
      }}
    >
      {/* Vedic temple & zodiac decorative background layer */}
      <div
        className="pointer-events-none absolute inset-0 -z-10 bg-cover bg-center bg-no-repeat"
        style={{ backgroundImage: 'url("/images/vedic-login-background.jpg?v=2")' }}
        aria-hidden="true"
      />

      {/* Top-left Back to Landing Page button */}
      <Link
        href="/"
        className="absolute left-3 top-3 z-20 inline-flex items-center gap-1.5 rounded-xl border-[1.5px] border-amber-500/80 bg-white/75 px-3.5 py-2 text-xs font-bold text-[#701414] shadow-sm backdrop-blur-md transition hover:border-[#701414]/60 hover:bg-white sm:left-6 sm:top-6 sm:text-sm"
      >
        <ArrowLeft className="h-4 w-4" />
        Back
      </Link>

      {/* Centered Login Card: matches Dashboard frosted glass card styling */}
      <main className="relative z-10 w-full max-w-[600px]">
        <div
          className="relative overflow-visible rounded-2xl border-[1.5px] border-amber-500/85 bg-white/65 px-4 pt-5 pb-6 shadow-[0_14px_38px_rgba(112,20,20,0.09)] ring-1 ring-inset ring-white/75 backdrop-blur-xl sm:rounded-3xl sm:px-10 sm:pt-6 sm:pb-7"
        >
          {/* Dual circular organization logos side by side */}
          <div className="flex items-center justify-center gap-4 sm:gap-7">
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img
              src="/images/vjsp-logo.png?v=2"
              alt={branding.organization_name}
              className="h-16 w-16 shrink-0 rounded-xl bg-white/90 object-cover shadow-sm sm:h-24 sm:w-24 lg:h-[116px] lg:w-[116px]"
            />
            <div
              className="h-12 w-px shrink-0 bg-gradient-to-b from-transparent via-[#E99A18]/70 to-transparent sm:h-20 lg:h-24"
              aria-hidden="true"
            />
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img
              src="/images/zodiac-logo.png"
              alt="Zodiac Chakra Emblem"
              className="h-16 w-16 shrink-0 rounded-full object-contain sm:h-24 sm:w-24 lg:h-[116px] lg:w-[116px]"
            />
          </div>

          {/* Organization Headings (Hindi + English) */}
          <div className="mt-2.5 text-center sm:mt-3">
            <h1
              className="text-xl font-bold leading-snug tracking-tight text-[#701414] sm:text-2xl lg:text-[28px]"
              style={{
                fontFamily: hindiOrgName
                  ? "var(--font-devanagari), serif"
                  : "var(--font-cinzel), Georgia, serif",
              }}
            >
              {hindiOrgName || branding.organization_name}
            </h1>
            {isDefaultOrg ? (
              <p
                className="mt-0.5 text-xs font-semibold text-[#003D85] sm:text-sm lg:text-[15px]"
                style={{ fontFamily: "var(--font-devanagari), serif" }}
              >
                शोभनाथ ज्योतिष संस्थान कोरांव प्रयागराज उत्तर प्रदेश
              </p>
            ) : branding.tagline ? (
              <p className="mt-0.5 text-xs font-semibold text-[#003D85] sm:text-sm lg:text-[15px]">
                {branding.tagline}
              </p>
            ) : null}
          </div>

          {/* Decorative horizontal golden divider with lotus symbol */}
          <div className="mx-auto my-2 flex max-w-md items-center justify-center gap-3 sm:my-2.5" aria-hidden="true">
            <div className="h-px flex-1 bg-gradient-to-r from-transparent via-[#E99A18]/65 to-[#F4C542]" />
            <GoldLotus className="h-5 w-10 shrink-0" />
            <div className="h-px flex-1 bg-gradient-to-l from-transparent via-[#E99A18]/65 to-[#F4C542]" />
          </div>

          {/* English Organization Heading & Flanked Subtitle */}
          <div className="text-center">
            {isDefaultOrg || hindiOrgName ? (
              <h2
                className="text-base font-bold tracking-wide text-[#701414] sm:text-xl lg:text-[22px]"
                style={{ fontFamily: "var(--font-cinzel), Georgia, serif" }}
              >
                {branding.organization_name}
              </h2>
            ) : null}
            <div className="mx-auto mt-1 flex max-w-sm items-center justify-center gap-3">
              <span className="h-px flex-1 bg-gradient-to-r from-transparent to-[#E99A18]/75" aria-hidden="true" />
              <span className="text-xs font-medium tracking-wide text-[#701414]/85 sm:text-[13px]">
                {mode === "register"
                  ? "Create Account & Generate Your Kundli"
                  : isDefaultOrg
                    ? branding.tagline || "Kundli Portal Sign-In"
                    : "Kundli Portal Sign-In"}
              </span>
              <span className="h-px flex-1 bg-gradient-to-l from-transparent to-[#E99A18]/75" aria-hidden="true" />
            </div>
          </div>

          {/* Form container kept comfortably proportioned inside the card */}
          <div className="mx-auto mt-3.5 max-w-[440px] sm:mt-4">
            {/* Sign In / Register switcher */}
            <div
              className="mb-3 grid grid-cols-2 rounded-xl border border-amber-500/45 bg-white/70 p-1 backdrop-blur-sm"
              role="tablist"
              aria-label="Account access mode"
            >
              <button
                type="button"
                role="tab"
                aria-selected={mode === "login"}
                onClick={() => switchMode("login")}
                className={`rounded-lg py-2 text-xs font-semibold transition sm:text-sm ${mode === "login"
                  ? "bg-[#701414] text-white shadow-sm"
                  : "text-[#701414]/80 hover:text-[#480D0D]"
                  }`}
              >
                Sign In
              </button>
              <button
                type="button"
                role="tab"
                aria-selected={mode === "register"}
                onClick={() => switchMode("register")}
                className={`rounded-lg py-2 text-xs font-semibold transition sm:text-sm ${mode === "register"
                  ? "bg-[#701414] text-white shadow-sm"
                  : "text-[#701414]/80 hover:text-[#480D0D]"
                  }`}
              >
                Register
              </button>
            </div>

            {reason === "timeout" && (
              <div className="mb-3 rounded-xl border border-[#F4C542] bg-[#FFF4E4]/80 px-3 py-2 text-xs leading-relaxed text-[#701414] backdrop-blur-sm sm:px-3.5">
                Your session expired due to inactivity. Please sign in again to continue.
              </div>
            )}
            {reason === "session_expired" && (
              <div className="mb-3 rounded-xl border border-amber-500/40 bg-white/70 px-3 py-2 text-xs leading-relaxed text-[#701414] backdrop-blur-sm sm:px-3.5">
                Please sign in or register an account to access the Kundli portal.
              </div>
            )}

            {error && (
              <div
                role="alert"
                className="mb-3 rounded-xl border border-red-200 bg-red-50 px-3.5 py-2 text-xs text-red-800 sm:text-sm"
              >
                {error}
              </div>
            )}

            {mode === "login" ? (
              <form onSubmit={handleSubmit} className="space-y-3" noValidate>
                <div>
                  <label htmlFor="identifier" className="sr-only">
                    Username or Email
                  </label>
                  <div className="relative">
                    <span
                      className="pointer-events-none absolute left-3 top-1/2 flex h-7 w-7 -translate-y-1/2 items-center justify-center rounded-full bg-[#FFF0CF] text-[#E99A18]"
                      aria-hidden="true"
                    >
                      <User className="h-4 w-4" />
                    </span>
                    <input
                      id="identifier"
                      name="identifier"
                      type="text"
                      autoComplete="username"
                      value={identifier}
                      onChange={(e) => setIdentifier(e.target.value)}
                      placeholder="Username or Email"
                      className="h-11 w-full rounded-xl border border-stone-200 bg-white/90 pl-12 pr-4 text-sm text-[#480D0D] placeholder:text-[#96877E] transition focus:border-amber-400 focus:bg-white focus:outline-none focus:ring-2 focus:ring-amber-200 sm:h-[46px]"
                    />
                  </div>
                </div>

                <div>
                  <label htmlFor="password" className="sr-only">
                    Password
                  </label>
                  <div className="relative">
                    <span
                      className="pointer-events-none absolute left-3 top-1/2 flex h-7 w-7 -translate-y-1/2 items-center justify-center rounded-full bg-[#FFF0CF] text-[#E99A18]"
                      aria-hidden="true"
                    >
                      <Lock className="h-4 w-4" />
                    </span>
                    <input
                      id="password"
                      name="password"
                      type={showPassword ? "text" : "password"}
                      autoComplete="current-password"
                      value={password}
                      onChange={(e) => setPassword(e.target.value)}
                      placeholder="Password"
                      className="h-11 w-full rounded-xl border border-stone-200 bg-white/90 pl-12 pr-11 text-sm text-[#480D0D] placeholder:text-[#96877E] transition focus:border-amber-400 focus:bg-white focus:outline-none focus:ring-2 focus:ring-amber-200 sm:h-[46px]"
                    />
                    <button
                      type="button"
                      onClick={() => setShowPassword((prev) => !prev)}
                      aria-label={showPassword ? "Hide password" : "Show password"}
                      className="absolute right-3 top-1/2 -translate-y-1/2 rounded-lg p-1.5 text-[#96877E] transition hover:bg-[#FFF0CF]/70 hover:text-[#701414]"
                    >
                      {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                    </button>
                  </div>
                </div>

                <button
                  type="submit"
                  disabled={submitting}
                  className="relative flex h-12 w-full items-center justify-center gap-2.5 overflow-hidden rounded-xl border border-[#F4C542]/45 text-sm font-bold text-white shadow-md transition hover:brightness-110 active:scale-[0.99] disabled:cursor-not-allowed disabled:opacity-65 sm:h-[52px] sm:text-base"
                  style={{
                    background:
                      "linear-gradient(90deg, #480D0D 0%, #701414 50%, #480D0D 100%)",
                  }}
                >
                  {/* eslint-disable-next-line @next/next/no-img-element */}
                  <img
                    src="/images/corner-mandala.png"
                    alt=""
                    aria-hidden="true"
                    className="pointer-events-none absolute left-0 top-0 h-full w-auto opacity-45"
                  />
                  {/* eslint-disable-next-line @next/next/no-img-element */}
                  <img
                    src="/images/corner-mandala.png"
                    alt=""
                    aria-hidden="true"
                    className="pointer-events-none absolute right-0 top-0 h-full w-auto -scale-x-100 opacity-45"
                  />
                  <span className="relative z-10 inline-flex items-center gap-2">
                    {submitting ? (
                      <>
                        <Loader2 className="h-4 w-4 animate-spin text-[#F4C542]" />
                        Signing in...
                      </>
                    ) : (
                      <>
                        Sign In
                        <ArrowRight className="h-4 w-4" />
                      </>
                    )}
                  </span>
                </button>
              </form>
            ) : (
              <form onSubmit={handleSubmit} className="space-y-3" noValidate>
                <div>
                  <label htmlFor="reg_name" className="sr-only">
                    Full Name
                  </label>
                  <div className="relative">
                    <span
                      className="pointer-events-none absolute left-3 top-1/2 flex h-7 w-7 -translate-y-1/2 items-center justify-center rounded-full bg-[#FFF0CF] text-[#E99A18]"
                      aria-hidden="true"
                    >
                      <User className="h-4 w-4" />
                    </span>
                    <input
                      id="reg_name"
                      name="full_name"
                      type="text"
                      autoComplete="name"
                      value={regName}
                      onChange={(e) => setRegName(e.target.value)}
                      placeholder="Full Name"
                      className="h-11 w-full rounded-xl border border-stone-200 bg-white/90 pl-12 pr-4 text-sm text-[#480D0D] placeholder:text-[#96877E] transition focus:border-amber-400 focus:bg-white focus:outline-none focus:ring-2 focus:ring-amber-200 sm:h-[46px]"
                    />
                  </div>
                </div>

                <div>
                  <label htmlFor="reg_email" className="sr-only">
                    Email Address
                  </label>
                  <div className="relative">
                    <span
                      className="pointer-events-none absolute left-3 top-1/2 flex h-7 w-7 -translate-y-1/2 items-center justify-center rounded-full bg-[#FFF0CF] text-[#E99A18]"
                      aria-hidden="true"
                    >
                      <Mail className="h-4 w-4" />
                    </span>
                    <input
                      id="reg_email"
                      name="email"
                      type="email"
                      autoComplete="email"
                      value={regEmail}
                      onChange={(e) => setRegEmail(e.target.value)}
                      placeholder="Email Address"
                      className="h-11 w-full rounded-xl border border-stone-200 bg-white/90 pl-12 pr-4 text-sm text-[#480D0D] placeholder:text-[#96877E] transition focus:border-amber-400 focus:bg-white focus:outline-none focus:ring-2 focus:ring-amber-200 sm:h-[46px]"
                    />
                  </div>
                </div>

                <div>
                  <label htmlFor="reg_mobile" className="sr-only">
                    Mobile Number
                  </label>
                  <div className="relative">
                    <span
                      className="pointer-events-none absolute left-3 top-1/2 flex h-7 w-7 -translate-y-1/2 items-center justify-center rounded-full bg-[#FFF0CF] text-[#E99A18]"
                      aria-hidden="true"
                    >
                      <Phone className="h-4 w-4" />
                    </span>
                    <input
                      id="reg_mobile"
                      name="mobile"
                      type="tel"
                      inputMode="numeric"
                      autoComplete="tel"
                      value={regMobile}
                      onChange={(e) => setRegMobile(e.target.value)}
                      placeholder="Mobile Number (10 digits)"
                      className="h-11 w-full rounded-xl border border-stone-200 bg-white/90 pl-12 pr-4 text-sm text-[#480D0D] placeholder:text-[#96877E] transition focus:border-amber-400 focus:bg-white focus:outline-none focus:ring-2 focus:ring-amber-200 sm:h-[46px]"
                    />
                  </div>
                </div>

                <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                  <div className="relative">
                    <label htmlFor="reg_password" className="sr-only">
                      Password
                    </label>
                    <span
                      className="pointer-events-none absolute left-3 top-1/2 flex h-7 w-7 -translate-y-1/2 items-center justify-center rounded-full bg-[#FFF0CF] text-[#E99A18]"
                      aria-hidden="true"
                    >
                      <Lock className="h-4 w-4" />
                    </span>
                    <input
                      id="reg_password"
                      name="new_password"
                      type={showRegPassword ? "text" : "password"}
                      autoComplete="new-password"
                      value={regPassword}
                      onChange={(e) => setRegPassword(e.target.value)}
                      placeholder="Password (min 6)"
                      className="h-11 w-full rounded-xl border border-stone-200 bg-white/90 pl-12 pr-10 text-sm text-[#480D0D] placeholder:text-[#96877E] transition focus:border-amber-400 focus:bg-white focus:outline-none focus:ring-2 focus:ring-amber-200 sm:h-[46px]"
                    />
                    <button
                      type="button"
                      onClick={() => setShowRegPassword((prev) => !prev)}
                      aria-label={showRegPassword ? "Hide password" : "Show password"}
                      className="absolute right-2.5 top-1/2 -translate-y-1/2 rounded-lg p-1.5 text-[#96877E] transition hover:bg-[#FFF0CF]/70 hover:text-[#701414]"
                    >
                      {showRegPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                    </button>
                  </div>

                  <div className="relative">
                    <label htmlFor="reg_confirm_password" className="sr-only">
                      Confirm Password
                    </label>
                    <span
                      className="pointer-events-none absolute left-3 top-1/2 flex h-7 w-7 -translate-y-1/2 items-center justify-center rounded-full bg-[#FFF0CF] text-[#E99A18]"
                      aria-hidden="true"
                    >
                      <Lock className="h-4 w-4" />
                    </span>
                    <input
                      id="reg_confirm_password"
                      name="confirm_password"
                      type={showRegPassword ? "text" : "password"}
                      autoComplete="new-password"
                      value={regConfirmPassword}
                      onChange={(e) => setRegConfirmPassword(e.target.value)}
                      placeholder="Confirm Password"
                      className="h-11 w-full rounded-xl border border-stone-200 bg-white/90 pl-12 pr-4 text-sm text-[#480D0D] placeholder:text-[#96877E] transition focus:border-amber-400 focus:bg-white focus:outline-none focus:ring-2 focus:ring-amber-200 sm:h-[46px]"
                    />
                  </div>
                </div>

                <button
                  type="submit"
                  disabled={submitting}
                  className="relative flex h-12 w-full items-center justify-center gap-2.5 overflow-hidden rounded-xl border border-[#F4C542]/45 text-sm font-bold text-white shadow-md transition hover:brightness-110 active:scale-[0.99] disabled:cursor-not-allowed disabled:opacity-65 sm:h-[52px] sm:text-base"
                  style={{
                    background:
                      "linear-gradient(90deg, #480D0D 0%, #701414 50%, #480D0D 100%)",
                  }}
                >
                  {/* eslint-disable-next-line @next/next/no-img-element */}
                  <img
                    src="/images/corner-mandala.png"
                    alt=""
                    aria-hidden="true"
                    className="pointer-events-none absolute left-0 top-0 h-full w-auto opacity-45"
                  />
                  {/* eslint-disable-next-line @next/next/no-img-element */}
                  <img
                    src="/images/corner-mandala.png"
                    alt=""
                    aria-hidden="true"
                    className="pointer-events-none absolute right-0 top-0 h-full w-auto -scale-x-100 opacity-45"
                  />
                  <span className="relative z-10 inline-flex items-center gap-2">
                    {submitting ? (
                      <>
                        <Loader2 className="h-4 w-4 animate-spin text-[#F4C542]" />
                        Creating account...
                      </>
                    ) : (
                      <>
                        <UserPlus className="h-4 w-4" />
                        Register &amp; Continue
                      </>
                    )}
                  </span>
                </button>
              </form>
            )}

            <p className="mt-3 text-center text-[11px] leading-relaxed text-[#96877E]">
              {mode === "login" ? (
                <>
                  New here?{" "}
                  <button
                    type="button"
                    onClick={() => switchMode("register")}
                    className="font-semibold text-[#701414] underline hover:text-[#480D0D]"
                  >
                    Register an account
                  </button>{" "}
                  to generate and save your Kundlis.
                </>
              ) : (
                <>
                  Already have an account?{" "}
                  <button
                    type="button"
                    onClick={() => switchMode("login")}
                    className="font-semibold text-[#701414] underline hover:text-[#480D0D]"
                  >
                    Sign In
                  </button>{" "}
                  using your saved email and password.
                </>
              )}
            </p>
          </div>

          {/* Decorative curved golden bottom edge + centered lotus icon */}
          <svg
            className="pointer-events-none absolute -bottom-[10px] left-1/2 h-4 w-64 -translate-x-1/2 sm:w-80"
            viewBox="0 0 320 18"
            fill="none"
            aria-hidden="true"
          >
            <path
              d="M8,2 C105,2 130,15 160,15 C190,15 215,2 312,2"
              fill="#FFFCF7"
              stroke="#F4C542"
              strokeWidth="2"
              strokeLinecap="round"
            />
          </svg>
          <div
            className="pointer-events-none absolute -bottom-3.5 left-1/2 -translate-x-1/2"
            aria-hidden="true"
          >
            <GoldLotus className="h-7 w-14 drop-shadow-sm" />
          </div>
        </div>
      </main>
    </div>
  );
}

export default function LoginPage() {
  return (
    <Suspense
      fallback={
        <div className="flex min-h-screen items-center justify-center bg-[#FFF4E4] text-sm text-[#96877E]">
          Loading...
        </div>
      }
    >
      <LoginFormContent />
    </Suspense>
  );
}

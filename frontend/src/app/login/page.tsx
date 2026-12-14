"use client";

import { Suspense, useEffect, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { ArrowRight, Eye, EyeOff, Loader2, Lock, User } from "lucide-react";
import { api, ApiError } from "@/lib/api";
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

function LoginFormContent() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const reason = searchParams.get("reason");

  const [branding, setBranding] = useState<PublicBranding>({
    organization_name: "Vedic Jyotish Sansthan Prayagraj",
    tagline: "Authorized Staff Sign-In",
    primary_color: "#701414",
    secondary_color: "#F4C542",
    accent_color: "#FFF4E4",
    has_logo: false,
  });
  const [identifier, setIdentifier] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    api
      .getPublicBranding()
      .then(setBranding)
      .catch(() => { });
  }, []);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);

    if (!identifier.trim()) {
      setError("Please enter your staff username or email address.");
      return;
    }
    if (!password) {
      setError("Please enter your password.");
      return;
    }

    setSubmitting(true);
    try {
      await api.login(identifier.trim(), password);
      router.replace("/dashboard");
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

  return (
    <div
      className="relative isolate flex min-h-[100dvh] w-full flex-col items-center justify-center overflow-x-hidden px-3 py-4 sm:px-6 sm:py-5"
      style={{
        fontFamily: "var(--font-inter), ui-sans-serif, system-ui, sans-serif",
        background:
          "radial-gradient(ellipse at center, #FFFCF5 0%, #FFF2DC 55%, #F5D7A5 100%)",
      }}
    >
      {/* Transparent Vedic decorative background layer */}
      <div
        className="pointer-events-none absolute inset-0 -z-10 bg-cover bg-center bg-no-repeat 2xl:bg-[length:100%_100%]"
        style={{ backgroundImage: 'url("/images/vedic-login-background.png")' }}
        aria-hidden="true"
      />

      {/* Centered Login Card: fits cleanly within a single viewport without scrolling */}
      <main className="relative z-10 w-[92%] max-w-[600px]">
        <div
          className="relative overflow-visible rounded-[32px] border border-[#E99A18]/45 bg-[#FFFCF7] px-5 pt-5 pb-6 sm:rounded-[38px] sm:px-10 sm:pt-6 sm:pb-7"
          style={{
            boxShadow:
              "0 22px 54px rgba(112, 20, 20, 0.12), 0 6px 26px rgba(244, 197, 66, 0.16)",
          }}
        >
          {/* Dual circular organization logos side by side */}
          <div className="flex items-center justify-center gap-4 sm:gap-7">
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img
              src={branding.has_logo ? "/api/settings/logo" : "/images/vjsp-logo.png"}
              alt={branding.organization_name}
              className="h-20 w-20 shrink-0 rounded-full object-contain sm:h-24 sm:w-24 lg:h-[116px] lg:w-[116px]"
            />
            <div
              className="h-16 w-px shrink-0 bg-gradient-to-b from-transparent via-[#E99A18]/70 to-transparent sm:h-20 lg:h-24"
              aria-hidden="true"
            />
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img
              src="/images/zodiac-logo.png"
              alt="Zodiac Chakra Emblem"
              className="h-20 w-20 shrink-0 rounded-full object-contain sm:h-24 sm:w-24 lg:h-[116px] lg:w-[116px]"
            />
          </div>

          {/* Hindi Headings */}
          <div className="mt-2.5 text-center sm:mt-3">
            <h1
              className="text-xl font-bold leading-snug tracking-tight text-[#701414] sm:text-2xl lg:text-[28px]"
              style={{ fontFamily: "var(--font-devanagari), serif" }}
            >
              वैदिक ज्योतिष संस्थान प्रयागराज
            </h1>
            <p
              className="mt-0.5 text-xs font-semibold text-[#003D85] sm:text-sm lg:text-[15px]"
              style={{ fontFamily: "var(--font-devanagari), serif" }}
            >
              शोभनाथ ज्योतिष संस्थान कोरांव प्रयागराज उत्तर प्रदेश
            </p>
          </div>

          {/* Decorative horizontal golden divider with lotus symbol */}
          <div className="mx-auto my-2 flex max-w-md items-center justify-center gap-3 sm:my-2.5" aria-hidden="true">
            <div className="h-px flex-1 bg-gradient-to-r from-transparent via-[#E99A18]/65 to-[#F4C542]" />
            <GoldLotus className="h-5 w-10 shrink-0" />
            <div className="h-px flex-1 bg-gradient-to-l from-transparent via-[#E99A18]/65 to-[#F4C542]" />
          </div>

          {/* English Organization Heading & Flanked Subtitle */}
          <div className="text-center">
            <h2
              className="text-base font-bold tracking-wide text-[#701414] sm:text-xl lg:text-[22px]"
              style={{ fontFamily: "var(--font-cinzel), Georgia, serif" }}
            >
              {branding.organization_name}
            </h2>
            <div className="mx-auto mt-1 flex max-w-sm items-center justify-center gap-3">
              <span className="h-px flex-1 bg-gradient-to-r from-transparent to-[#E99A18]/75" aria-hidden="true" />
              <span className="text-xs font-medium tracking-wide text-[#701414]/85 sm:text-[13px]">
                {branding.tagline || "Authorized Staff Sign-In"}
              </span>
              <span className="h-px flex-1 bg-gradient-to-l from-transparent to-[#E99A18]/75" aria-hidden="true" />
            </div>
          </div>

          {/* Form container kept comfortably proportioned inside the card */}
          <div className="mx-auto mt-3.5 max-w-[440px] sm:mt-4">
            {reason === "timeout" && (
              <div className="mb-3 rounded-xl border border-[#F4C542] bg-[#FFF4E4] px-3.5 py-2 text-xs text-[#701414]">
                Your session expired due to inactivity. Please sign in again to continue.
              </div>
            )}
            {reason === "session_expired" && (
              <div className="mb-3 rounded-xl border border-[#DFC7A7] bg-[#FFF8EE] px-3.5 py-2 text-xs text-[#701414]">
                Please sign in with your staff credentials to access the Kundli portal.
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
                    className="h-11 w-full rounded-xl border border-[#DFC7A7] bg-[#FFFDF8] pl-12 pr-4 text-sm text-[#480D0D] placeholder:text-[#96877E] transition focus:border-[#E99A18] focus:bg-white focus:outline-none focus:ring-2 focus:ring-[#F4C542]/60 sm:h-[46px]"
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
                    className="h-11 w-full rounded-xl border border-[#DFC7A7] bg-[#FFFDF8] pl-12 pr-11 text-sm text-[#480D0D] placeholder:text-[#96877E] transition focus:border-[#E99A18] focus:bg-white focus:outline-none focus:ring-2 focus:ring-[#F4C542]/60 sm:h-[46px]"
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

            <p className="mt-3 text-center text-[11px] leading-relaxed text-[#96877E]">
              Sessions automatically sign out after inactivity. Contact your administrator for staff account setup.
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

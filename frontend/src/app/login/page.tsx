"use client";

import { Suspense, useEffect, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { Eye, EyeOff, Lock, Sparkles, User } from "lucide-react";
import { api, ApiError } from "@/lib/api";
import type { PublicBranding } from "@/types";

function LoginFormContent() {
  const router = useRouter();
  const searchParams = useSearchParams(); 
  const reason = searchParams.get("reason");

  const [branding, setBranding] = useState<PublicBranding>({
    organization_name: "Vedic Jyotish Sansthan Prayagraj",
    tagline: "Staff Kundli Portal",
    primary_color: "#7C2D12",
    secondary_color: "#B45309",
    accent_color: "#FFFBEB",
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
      .catch(() => {});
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
    <div className="flex min-h-screen flex-col items-center justify-center bg-parchment px-4 py-12">
      <div className="w-full max-w-md rounded-2xl border border-stone-200 bg-white p-8 shadow-sm">
        <div className="flex flex-col items-center text-center">
          {branding.has_logo ? (
            // eslint-disable-next-line @next/next/no-img-element
            <img
              src="/api/settings/logo"
              alt={branding.organization_name}
              className="h-16 w-16 rounded-xl border border-stone-200 object-contain p-1"
            />
          ) : (
            <div className="flex h-14 w-14 items-center justify-center rounded-xl border border-amber-300 bg-amber-50 text-terracotta">
              <Sparkles className="h-7 w-7" />
            </div>
          )}
          <h1 className="mt-4 text-xl font-bold tracking-tight text-stone-900">
            {branding.organization_name}
          </h1>
          <p className="mt-1 text-sm text-stone-500">
            {branding.tagline || "Authorized Staff Sign-In"}
          </p>
        </div>

        {reason === "timeout" && (
          <div className="mt-5 rounded-lg border border-amber-300 bg-amber-50 px-3.5 py-2.5 text-xs text-amber-900">
            Your session expired due to inactivity. Please sign in again to continue.
          </div>
        )}
        {reason === "session_expired" && (
          <div className="mt-5 rounded-lg border border-stone-300 bg-stone-50 px-3.5 py-2.5 text-xs text-stone-700">
            Please sign in with your staff credentials to access the Kundli portal.
          </div>
        )}

        {error && (
          <div
            role="alert"
            className="mt-5 rounded-lg border border-red-200 bg-red-50 px-3.5 py-2.5 text-sm text-red-800"
          >
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="mt-6 space-y-4" noValidate>
          <div>
            <label htmlFor="identifier" className="block text-sm font-medium text-stone-800">
              Username or Email
            </label>
            <div className="relative mt-1.5">
              <User className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-stone-400" />
              <input
                id="identifier"
                name="identifier"
                type="text"
                autoComplete="username"
                value={identifier}
                onChange={(e) => setIdentifier(e.target.value)}
                placeholder="staff@organization.org"
                className="w-full rounded-lg border border-stone-300 bg-white py-2 pl-9 pr-3 text-sm text-stone-900 placeholder:text-stone-400 focus:border-terracotta focus:outline-none focus:ring-2 focus:ring-amber-200"
              />
            </div>
          </div>

          <div>
            <label htmlFor="password" className="block text-sm font-medium text-stone-800">
              Password
            </label>
            <div className="relative mt-1.5">
              <Lock className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-stone-400" />
              <input
                id="password"
                name="password"
                type={showPassword ? "text" : "password"}
                autoComplete="current-password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="Enter your password"
                className="w-full rounded-lg border border-stone-300 bg-white py-2 pl-9 pr-10 text-sm text-stone-900 placeholder:text-stone-400 focus:border-terracotta focus:outline-none focus:ring-2 focus:ring-amber-200"
              />
              <button
                type="button"
                onClick={() => setShowPassword((prev) => !prev)}
                aria-label={showPassword ? "Hide password" : "Show password"}
                className="absolute right-2.5 top-2 rounded p-0.5 text-stone-500 hover:bg-stone-100 hover:text-stone-800"
              >
                {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
              </button>
            </div>
          </div>

          <button
            type="submit"
            disabled={submitting}
            className="w-full rounded-lg bg-terracotta px-4 py-2.5 text-sm font-semibold text-white shadow-xs transition hover:bg-stone-900 disabled:opacity-60"
          >
            {submitting ? "Signing in..." : "Sign In"}
          </button>
        </form>

        <p className="mt-6 text-center text-xs text-stone-400">
          Sessions automatically sign out after inactivity. Contact your administrator for staff account setup.
        </p>
      </div>
    </div>
  );
}

export default function LoginPage() {
  return (
    <Suspense fallback={<div className="flex min-h-screen items-center justify-center bg-parchment text-sm text-stone-500">Loading...</div>}>
      <LoginFormContent />
    </Suspense>
  );
}

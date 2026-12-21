"use client";

import { useEffect, useState } from "react";
import { Check, CreditCard, Loader2 } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { api, ApiError } from "@/lib/api";
import type { PlanItem } from "@/types";

function formatInr(amount: number): string {
  return `₹${Number.isInteger(amount) ? amount.toLocaleString("en-IN") : amount.toFixed(2)}`;
}

function getPlanBadge(slug: PlanItem["slug"]) {
  if (slug === "business") {
    return {
      label: "Premium",
      className: "border-amber-500/70 bg-gradient-to-r from-[#5F1218] to-[#7C2D12] text-[#F3D37A]",
    };
  }
  if (slug === "personal") {
    return {
      label: "Basic",
      className: "border-amber-400 bg-amber-100 text-amber-900",
    };
  }
  return {
    label: "Free",
    className: "border-stone-300 bg-stone-100 text-stone-700",
  };
}

function PlansContent() {
  const [plans, setPlans] = useState<PlanItem[]>([]);
  const [billing, setBilling] = useState<"monthly" | "yearly">("monthly");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError(null);
    api
      .listPlans()
      .then((list) => {
        if (active) setPlans(list);
      })
      .catch((err) => {
        if (active) {
          setError(err instanceof ApiError ? err.message : "Failed to load plans.");
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  return (
    <div className="space-y-6">
      {/* Header + billing cycle toggle */}
      <div className="flex flex-col gap-4 rounded-2xl border-[1.5px] border-amber-500/80 bg-white/75 p-5 shadow-sm backdrop-blur-md sm:flex-row sm:items-center sm:justify-between">
        <div>
          <div className="flex items-center gap-2">
            <CreditCard className="h-5 w-5 text-[#7C2D12]" />
            <h1 className="text-xl font-bold text-[#480D0D]">Kundli Plans</h1>
          </div>
          <p className="mt-1 text-sm text-stone-600">
            Compare available Free, Basic, and Premium plans with their Kundli generation limits.
          </p>
        </div>

        <div
          className="inline-flex self-start rounded-xl border border-amber-500/50 bg-white/80 p-1 shadow-sm sm:self-auto"
          role="group"
          aria-label="Billing cycle"
        >
          <button
            type="button"
            onClick={() => setBilling("monthly")}
            className={`rounded-lg px-4 py-1.5 text-sm font-semibold transition ${
              billing === "monthly"
                ? "bg-[#5F1218] text-[#F3D37A] shadow-sm"
                : "text-stone-700 hover:text-[#480D0D]"
            }`}
          >
            Monthly
          </button>
          <button
            type="button"
            onClick={() => setBilling("yearly")}
            className={`rounded-lg px-4 py-1.5 text-sm font-semibold transition ${
              billing === "yearly"
                ? "bg-[#5F1218] text-[#F3D37A] shadow-sm"
                : "text-stone-700 hover:text-[#480D0D]"
            }`}
          >
            Yearly
          </button>
        </div>
      </div>

      {error && (
        <div role="alert" className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800">
          {error}
        </div>
      )}

      {loading ? (
        <div className="flex justify-center py-14">
          <Loader2 className="h-7 w-7 animate-spin text-amber-700" />
        </div>
      ) : (
        <div className="grid gap-5 md:grid-cols-3">
          {plans.map((plan) => {
            const badge = getPlanBadge(plan.slug);
            const isFree = plan.slug === "free";
            const isPremium = plan.slug === "business";
            const activePrice = billing === "yearly" ? plan.yearly_price : plan.monthly_price;
            const periodLabel = billing === "yearly" ? "/ year" : "/ month";

            return (
              <div
                key={plan.id}
                className={`relative flex flex-col justify-between rounded-2xl border-[1.5px] p-6 shadow-sm backdrop-blur-md transition ${
                  isPremium
                    ? "border-amber-600 bg-gradient-to-b from-[#FFFDF7] to-[#FFF4D6] shadow-[0_10px_28px_rgba(95,18,24,0.12)]"
                    : "border-amber-500/75 bg-white/85"
                }`}
              >
                <div>
                  <div className="flex items-center justify-between gap-2">
                    <h2 className="text-lg font-bold text-[#480D0D]">{plan.name}</h2>
                    {!isPremium && (
                      <span
                        className={`inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-[11px] font-semibold uppercase tracking-wide ${badge.className}`}
                      >
                        {badge.label}
                      </span>
                    )}
                  </div>

                  {/* Price block */}
                  <div className="mt-4 border-b border-amber-200/80 pb-4">
                    {isFree ? (
                      <div>
                        <div className="text-3xl font-bold text-[#480D0D]">Free</div>
                        <p className="mt-1 text-xs text-stone-600">
                          {plan.per_kundli_price > 0
                            ? `${formatInr(plan.per_kundli_price)} per extra Kundli`
                            : "Starter plan for trying Kundli generation"}
                        </p>
                      </div>
                    ) : (
                      <div>
                        <div className="flex items-baseline gap-1.5">
                          <span className="text-3xl font-bold text-[#480D0D]">
                            {formatInr(activePrice)}
                          </span>
                          <span className="text-sm font-medium text-stone-600">{periodLabel}</span>
                        </div>
                        <p className="mt-1 text-xs text-stone-600">
                          {billing === "yearly"
                            ? `${formatInr(plan.monthly_price)} / month if billed monthly`
                            : `${formatInr(plan.yearly_price)} / year if billed yearly`}
                        </p>
                      </div>
                    )}
                  </div>

                  {/* Included limits */}
                  <ul className="mt-4 space-y-2.5 text-sm text-stone-700">
                    {isFree ? (
                      <>
                        <li className="flex items-center gap-2">
                          <Check className="h-4 w-4 shrink-0 text-emerald-700" />
                          <span>
                            <strong className="text-stone-900">{plan.free_kundli_limit}</strong> free Kundli
                            {plan.free_kundli_limit === 1 ? "" : "s"} included
                          </span>
                        </li>
                        <li className="flex items-center gap-2">
                          <Check className="h-4 w-4 shrink-0 text-emerald-700" />
                          <span>
                            {plan.per_kundli_price > 0
                              ? `${formatInr(plan.per_kundli_price)} per additional Kundli`
                              : "No per-Kundli charge configured"}
                          </span>
                        </li>
                      </>
                    ) : (
                      <>
                        <li className="flex items-center gap-2">
                          <Check className="h-4 w-4 shrink-0 text-emerald-700" />
                          <span>
                            <strong className="text-stone-900">{plan.kundlis_per_day}</strong> Kundlis per day
                          </span>
                        </li>
                        <li className="flex items-center gap-2">
                          <Check className="h-4 w-4 shrink-0 text-emerald-700" />
                          <span>
                            <strong className="text-stone-900">{plan.kundlis_per_month}</strong> Kundlis per month
                          </span>
                        </li>
                        <li className="flex items-center gap-2">
                          <Check className="h-4 w-4 shrink-0 text-emerald-700" />
                          <span>
                            <strong className="text-stone-900">{plan.kundlis_per_year}</strong> Kundlis per year
                          </span>
                        </li>
                      </>
                    )}
                    <li className="flex items-center gap-2">
                      <Check className="h-4 w-4 shrink-0 text-emerald-700" />
                      <span>Multi-language Vedic PDF reports</span>
                    </li>
                    <li className="flex items-center gap-2">
                      <Check className="h-4 w-4 shrink-0 text-emerald-700" />
                      <span>Save &amp; download from Saved Kundlis</span>
                    </li>
                  </ul>
                </div>

                <div className="mt-6 rounded-xl border border-amber-200 bg-amber-50/70 px-3 py-2 text-center text-xs font-medium text-[#5F1218]">
                  {isFree
                    ? "Default starter tier"
                    : "Contact administrator to activate or upgrade"}
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}

export default function PlansPage() {
  return (
    <AppShell>
      {() => <PlansContent />}
    </AppShell>
  );
}

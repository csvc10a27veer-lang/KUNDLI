"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import {
  AlertCircle,
  Check,
  Clock,
  CreditCard,
  Loader2,
  Phone,
  RefreshCw,
  ShieldCheck,
  X,
} from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { api, ApiError } from "@/lib/api";
import {
  clearCheckoutRequestId,
  getOrCreateCheckoutRequestId,
  normalizeIndianPhoneInput,
  openCashfreeCheckout,
} from "@/lib/cashfree";
import type {
  BillingCycle,
  MyMembershipResponse,
  PaidPlanSlug,
  PlanItem,
  UserPublic,
} from "@/types";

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

function planDisplayName(slug: string): string {
  if (slug === "personal") return "Basic Plan";
  if (slug === "business") return "Premium Plan";
  return "Free Plan";
}

function PlansContent({ user }: { user: UserPublic }) {
  const [plans, setPlans] = useState<PlanItem[]>([]);
  const [membership, setMembership] = useState<MyMembershipResponse | null>(null);
  const isPurchaser = user.role === "user" || (user.role === "admin" && membership?.mode === "sandbox");
  const [billing, setBilling] = useState<BillingCycle>("monthly");
  const [loading, setLoading] = useState(true);
  const [busyPlan, setBusyPlan] = useState<PaidPlanSlug | null>(null);
  const [error, setError] = useState<string | null>(null);

  // Inline phone prompt state (when user has no valid profile mobile)
  const [phoneTarget, setPhoneTarget] = useState<PaidPlanSlug | null>(null);
  const [phoneInput, setPhoneInput] = useState(user.mobile || "");
  const [savePhone, setSavePhone] = useState(false);
  const [phoneError, setPhoneError] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [list, mem] = await Promise.all([api.listPlans(), api.getMyMembership()]);
      setPlans(list);
      setMembership(mem);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to load plans.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const initiateCheckout = async (
    planSlug: PaidPlanSlug,
    opts?: { phone?: string; saveToProfile?: boolean }
  ) => {
    setError(null);
    setBusyPlan(planSlug);
    const reqKey = `${planSlug}_${billing}`;
    const clientRequestId = getOrCreateCheckoutRequestId(reqKey);

    try {
      const order = await api.createPaymentOrder({
        plan_slug: planSlug,
        billing_cycle: billing,
        client_request_id: clientRequestId,
        customer_phone: opts?.phone,
        save_phone_to_profile: Boolean(opts?.saveToProfile),
      });

      if (order.payment_status === "COMPLETED") {
        clearCheckoutRequestId(reqKey);
        window.location.href = `/plans/return?order_id=${encodeURIComponent(order.order_id)}`;
        return;
      }

      if (!order.payment_session_id) {
        await loadData();
        setError(
          "Your checkout order is reserved and awaiting gateway confirmation. Please check its status in a moment."
        );
        return;
      }

      await openCashfreeCheckout({
        paymentSessionId: order.payment_session_id,
        mode: order.mode,
        redirectTarget: "_self",
      });
    } catch (err) {
      if (err instanceof ApiError && err.status === 422 && err.message.includes("PROFILE_INCOMPLETE_PHONE")) {
        setPhoneTarget(planSlug);
        setPhoneInput(user.mobile || "");
        setSavePhone(false);
        setPhoneError(null);
        return;
      }
      setError(err instanceof ApiError ? err.message : err instanceof Error ? err.message : "Failed to start checkout.");
      await loadData();
    } finally {
      setBusyPlan(null);
    }
  };

  const handleResumeOpenOrder = async () => {
    const open = membership?.open_order;
    if (!open) return;
    if (open.payment_status === "COMPLETED" || !open.payment_session_id) {
      window.location.href = `/plans/return?order_id=${encodeURIComponent(open.order_id)}`;
      return;
    }
    setError(null);
    setBusyPlan(open.plan_slug);
    try {
      await openCashfreeCheckout({
        paymentSessionId: open.payment_session_id,
        mode: open.mode,
        redirectTarget: "_self",
      });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not resume checkout.");
    } finally {
      setBusyPlan(null);
    }
  };

  const handlePhoneSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!phoneTarget) return;
    const normalized = normalizeIndianPhoneInput(phoneInput);
    if (!normalized) {
      setPhoneError("Enter a valid 10-digit Indian mobile number starting with 6–9.");
      return;
    }
    const target = phoneTarget;
    setPhoneTarget(null);
    await initiateCheckout(target, { phone: normalized, saveToProfile: savePhone });
  };

  const openOrder = membership?.open_order;
  const activePaidPlan =
    membership && (membership.membership_status === "personal" || membership.membership_status === "business")
      ? membership.membership_status
      : null;

  return (
    <div className="space-y-6">
      {/* Header + billing cycle toggle */}
      <div className="flex flex-col gap-4 rounded-2xl border-[1.5px] border-amber-500/80 bg-white/80 p-5 shadow-sm backdrop-blur-md sm:flex-row sm:items-center sm:justify-between">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <CreditCard className="h-5 w-5 text-[#7C2D12]" />
            <h1 className="text-xl font-bold text-[#480D0D]">Kundli Plans</h1>
            {membership?.mode === "sandbox" && (
              <span className="rounded-full border border-amber-400 bg-amber-100 px-2 py-0.5 text-[10px] font-bold uppercase tracking-wider text-amber-900">
                Sandbox Mode
              </span>
            )}
          </div>
          <p className="mt-1 text-sm text-stone-600">
            One-time 30-day (monthly) or 365-day (yearly) membership terms. No automatic renewal.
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
            Monthly (30 days)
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
            Yearly (365 days)
          </button>
        </div>
      </div>

      {/* Current membership banner */}
      {membership && (
        <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-amber-200 bg-[#FFFDF7] px-5 py-3.5 text-sm">
          <div className="flex items-center gap-2.5 text-stone-800">
            <ShieldCheck className="h-4 w-4 shrink-0 text-emerald-700" />
            <span>
              Current plan:{" "}
              <strong className="text-[#480D0D]">{planDisplayName(membership.plan)}</strong>
              {membership.membership_status === "expired" && (
                <span className="ml-2 rounded-full border border-red-200 bg-red-50 px-2 py-0.5 text-[11px] font-semibold text-red-700">
                  Expired
                </span>
              )}
              {membership.membership_expires_at && (
                <span className="ml-2 text-xs text-stone-600">
                  ({membership.membership_status === "expired" ? "Expired on " : "Valid until "}
                  {new Date(membership.membership_expires_at).toLocaleDateString("en-IN", {
                    day: "2-digit",
                    month: "short",
                    year: "numeric",
                  })}
                  )
                </span>
              )}
            </span>
          </div>
          {!isPurchaser && (
            <span className="text-xs font-medium text-stone-500">
              Read-only view for {user.role} accounts
            </span>
          )}
        </div>
      )}

      {/* Unresolved checkout banner */}
      {openOrder && (
        <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-amber-400 bg-amber-50 px-5 py-4 text-sm text-amber-950">
          <div className="flex items-start gap-2.5">
            <Clock className="mt-0.5 h-4 w-4 shrink-0 text-amber-700" />
            <div>
              <div className="font-semibold">
                {openOrder.payment_status === "COMPLETED"
                  ? "Payment received — activation in progress"
                  : `Unresolved checkout: ${openOrder.plan_name} (${openOrder.billing_cycle}, ₹${openOrder.amount_rupees})`}
              </div>
              <div className="text-xs text-amber-900/80">
                Reference: <span className="font-mono">{openOrder.support_reference}</span>
              </div>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <Link
              href={`/plans/return?order_id=${encodeURIComponent(openOrder.order_id)}`}
              className="inline-flex items-center gap-1.5 rounded-lg border border-amber-500/70 bg-white px-3 py-1.5 text-xs font-semibold text-[#480D0D] hover:bg-amber-100"
            >
              <RefreshCw className="h-3.5 w-3.5" />
              Check Status
            </Link>
            {openOrder.payment_status !== "COMPLETED" && openOrder.payment_session_id && (
              <button
                type="button"
                disabled={busyPlan !== null}
                onClick={handleResumeOpenOrder}
                className="inline-flex items-center gap-1.5 rounded-lg bg-[#5F1218] px-3 py-1.5 text-xs font-semibold text-[#F3D37A] hover:bg-[#430A0E] disabled:opacity-60"
              >
                Resume Payment
              </button>
            )}
          </div>
        </div>
      )}

      {error && (
        <div role="alert" className="flex items-center gap-2 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800">
          <AlertCircle className="h-4 w-4 shrink-0" />
          <span>{error}</span>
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
            const paidSlug = !isFree ? (plan.slug as PaidPlanSlug) : null;
            const activePrice = billing === "yearly" ? plan.yearly_price : plan.monthly_price;
            const durationDays = billing === "yearly" ? 365 : 30;
            const periodLabel = billing === "yearly" ? "/ 365 days" : "/ 30 days";

            const isSameOpenOrder =
              openOrder &&
              openOrder.plan_slug === plan.slug &&
              openOrder.billing_cycle === billing;
            const isBlockedSwitch =
              activePaidPlan !== null && paidSlug !== null && activePaidPlan !== paidSlug;
            const isRenewal = activePaidPlan !== null && paidSlug === activePaidPlan;
            const isBusy = busyPlan === paidSlug;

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
                          One-time payment • {durationDays} days • No auto-renewal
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
                    ) : plan.is_unlimited ? (
                      <>
                        <li className="flex items-center gap-2">
                          <Check className="h-4 w-4 shrink-0 text-emerald-700" />
                          <span>
                            <strong className="text-stone-900">Unlimited</strong> Kundlis per day
                          </span>
                        </li>
                        <li className="flex items-center gap-2">
                          <Check className="h-4 w-4 shrink-0 text-emerald-700" />
                          <span>
                            <strong className="text-stone-900">Unlimited</strong> Kundlis per month &amp; year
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

                {/* Action area */}
                <div className="mt-6">
                  {isFree ? (
                    <div className="rounded-xl border border-amber-200 bg-amber-50/70 px-3 py-2 text-center text-xs font-medium text-[#5F1218]">
                      Default starter tier
                    </div>
                  ) : !isPurchaser ? (
                    <div className="rounded-xl border border-stone-200 bg-stone-50 px-3 py-2 text-center text-xs font-medium text-stone-600">
                      Read-only for {user.role} accounts
                    </div>
                  ) : isBlockedSwitch ? (
                    <div className="rounded-xl border border-stone-200 bg-stone-100 px-3 py-2 text-center text-xs font-medium text-stone-600">
                      Active plan switch unavailable until expiry
                    </div>
                  ) : isSameOpenOrder ? (
                    <button
                      type="button"
                      disabled={busyPlan !== null}
                      onClick={handleResumeOpenOrder}
                      className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-amber-600 px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-amber-700 disabled:opacity-60"
                    >
                      {openOrder.payment_status === "COMPLETED"
                        ? "View Activation Status"
                        : "Resume Payment"}
                    </button>
                  ) : openOrder ? (
                    <div className="rounded-xl border border-amber-200 bg-amber-50 px-3 py-2 text-center text-xs font-medium text-amber-900">
                      Finish or resolve your open checkout first
                    </div>
                  ) : !membership?.checkout_enabled ? (
                    <div className="space-y-1.5">
                      <button
                        type="button"
                        disabled
                        className="inline-flex w-full cursor-not-allowed items-center justify-center gap-2 rounded-xl bg-stone-200 px-4 py-2.5 text-sm font-semibold text-stone-500"
                      >
                        <CreditCard className="h-4 w-4" />
                        {isRenewal
                          ? `Renew — ${formatInr(activePrice)} (${durationDays} days)`
                          : `Enroll — ${formatInr(activePrice)} (${durationDays} days)`}
                      </button>
                      <p className="text-center text-[11px] text-stone-500">
                        {!membership?.cashfree_configured
                          ? "Add Cashfree Sandbox credentials in backend/.env to activate Pay."
                          : "Online checkout is currently paused by admin."}
                      </p>
                    </div>
                  ) : (
                    <button
                      type="button"
                      disabled={busyPlan !== null}
                      onClick={() => initiateCheckout(paidSlug!)}
                      className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-[#5F1218] to-[#7C2D12] px-4 py-2.5 text-sm font-semibold text-[#F3D37A] shadow-sm transition hover:from-[#430A0E] hover:to-[#5F1218] disabled:opacity-60"
                    >
                      {isBusy ? (
                        <>
                          <Loader2 className="h-4 w-4 animate-spin" />
                          Opening checkout...
                        </>
                      ) : isRenewal ? (
                        `Renew — ${formatInr(activePrice)} (${durationDays} days)`
                      ) : (
                        `Enroll — ${formatInr(activePrice)} (${durationDays} days)`
                      )}
                    </button>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* Inline Mobile Number Modal (Cashfree requires 10-digit Indian mobile) */}
      {phoneTarget && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4 backdrop-blur-sm">
          <div
            role="dialog"
            aria-modal="true"
            className="w-full max-w-sm rounded-2xl border-[1.5px] border-amber-500/80 bg-[#FFFCF7] p-6 shadow-2xl"
          >
            <div className="flex items-start justify-between gap-2">
              <div className="flex items-center gap-2">
                <Phone className="h-4 w-4 text-[#7C2D12]" />
                <h3 className="text-base font-bold text-[#480D0D]">Mobile Number Required</h3>
              </div>
              <button
                type="button"
                onClick={() => setPhoneTarget(null)}
                className="rounded-lg p-1 text-stone-400 hover:bg-stone-100 hover:text-stone-700"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
            <p className="mt-2 text-xs text-stone-600">
              Cashfree requires a valid 10-digit Indian mobile number to create this checkout order.
            </p>
            <form onSubmit={handlePhoneSubmit} className="mt-4 space-y-3">
              <div>
                <label className="block text-xs font-semibold text-stone-700">Mobile Number</label>
                <input
                  type="tel"
                  inputMode="numeric"
                  placeholder="9876543210"
                  value={phoneInput}
                  onChange={(e) => setPhoneInput(e.target.value)}
                  className="mt-1 w-full rounded-xl border border-stone-300 bg-white px-3 py-2 text-sm focus:border-amber-500 focus:outline-none focus:ring-2 focus:ring-amber-200"
                />
              </div>
              <label className="flex items-center gap-2 text-xs text-stone-700">
                <input
                  type="checkbox"
                  checked={savePhone}
                  onChange={(e) => setSavePhone(e.target.checked)}
                  className="rounded border-stone-300 text-[#5F1218]"
                />
                Save this mobile number to my profile
              </label>
              {phoneError && (
                <p className="text-xs text-red-700">{phoneError}</p>
              )}
              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setPhoneTarget(null)}
                  className="rounded-xl border border-stone-200 bg-white px-4 py-2 text-xs font-semibold text-stone-700 hover:bg-stone-50"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="rounded-xl bg-[#5F1218] px-4 py-2 text-xs font-semibold text-[#F3D37A] hover:bg-[#430A0E]"
                >
                  Continue to Checkout
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}

export default function PlansPage() {
  return (
    <AppShell>
      {({ user }) => <PlansContent user={user} />}
    </AppShell>
  );
}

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
  Tag,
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
  CouponValidateResponse,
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
  const [pendingCouponCode, setPendingCouponCode] = useState<string | null>(null);

  // Two-step coupon popup before checkout
  const [couponModal, setCouponModal] = useState<{
    plan: PlanItem;
    step: "ask" | "apply";
  } | null>(null);
  const [couponInput, setCouponInput] = useState("");
  const [couponChecking, setCouponChecking] = useState(false);
  const [couponError, setCouponError] = useState<string | null>(null);
  const [appliedCoupon, setAppliedCoupon] = useState<CouponValidateResponse | null>(null);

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
    opts?: { phone?: string; saveToProfile?: boolean; couponCode?: string }
  ) => {
    setError(null);
    setBusyPlan(planSlug);
    const cleanCoupon = (opts?.couponCode || "").trim().toUpperCase();
    const reqKey = cleanCoupon ? `${planSlug}_${billing}_${cleanCoupon}` : `${planSlug}_${billing}`;
    let clientRequestId = getOrCreateCheckoutRequestId(reqKey);

    try {
      // If an earlier unpaid checkout is still open (e.g. user cancelled/pressed Back on Cashfree),
      // cancel it safely before creating a fresh payment order instead of showing Resume.
      const existingOpen = membership?.open_order;
      if (existingOpen && existingOpen.payment_status !== "COMPLETED") {
        const cancelled = await api.cancelPaymentOrder(existingOpen.order_id);
        clearCheckoutRequestId(`${existingOpen.plan_slug}_${existingOpen.billing_cycle}`);
        if (
          cancelled.payment_status === "COMPLETED" ||
          cancelled.fulfillment_status === "COMPLETED" ||
          cancelled.fulfillment_status === "NEEDS_REVIEW"
        ) {
          window.location.href = `/plans/return?order_id=${encodeURIComponent(cancelled.order_id)}`;
          return;
        }
        clientRequestId = getOrCreateCheckoutRequestId(reqKey);
      }

      const order = await api.createPaymentOrder({
        plan_slug: planSlug,
        billing_cycle: billing,
        client_request_id: clientRequestId,
        customer_phone: opts?.phone,
        save_phone_to_profile: Boolean(opts?.saveToProfile),
        coupon_code: cleanCoupon || undefined,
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
        setPendingCouponCode(cleanCoupon || null);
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

  const openCouponPrompt = (plan: PlanItem) => {
    setError(null);
    setCouponInput("");
    setCouponError(null);
    setAppliedCoupon(null);
    setCouponModal({ plan, step: "ask" });
  };

  const handleApplyCoupon = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!couponModal) return;
    const trimmed = couponInput.trim().toUpperCase();
    if (!trimmed) {
      setCouponError("Please enter or paste a coupon code.");
      return;
    }
    setCouponChecking(true);
    setCouponError(null);
    setAppliedCoupon(null);
    try {
      const result = await api.validateCoupon({
        code: trimmed,
        plan_slug: couponModal.plan.slug as PaidPlanSlug,
        billing_cycle: billing,
      });
      setAppliedCoupon(result);
    } catch (err) {
      setCouponError(err instanceof ApiError ? err.message : "Invalid coupon code.");
    } finally {
      setCouponChecking(false);
    }
  };

  const handleProceedWithCoupon = async (couponCode?: string) => {
    if (!couponModal) return;
    const slug = couponModal.plan.slug as PaidPlanSlug;
    setCouponModal(null);
    await initiateCheckout(slug, { couponCode });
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
    const savedCoupon = pendingCouponCode || undefined;
    setPhoneTarget(null);
    setPendingCouponCode(null);
    await initiateCheckout(target, {
      phone: normalized,
      saveToProfile: savePhone,
      couponCode: savedCoupon,
    });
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
        <div
          className={`flex flex-wrap items-center justify-between gap-3 rounded-2xl border px-5 py-3.5 text-sm ${
            activePaidPlan
              ? "border-emerald-300 bg-emerald-50/70"
              : "border-amber-200 bg-[#FFFDF7]"
          }`}
        >
          <div className="flex flex-wrap items-center gap-2.5 text-stone-800">
            <ShieldCheck className="h-4 w-4 shrink-0 text-emerald-700" />
            <span>
              {activePaidPlan ? "Active plan: " : "Current plan: "}
              <strong className="text-[#480D0D]">{planDisplayName(membership.plan)}</strong>
            </span>
            {activePaidPlan && (
              <span className="inline-flex items-center gap-1 rounded-full border border-emerald-300 bg-emerald-100 px-2.5 py-0.5 text-[11px] font-bold uppercase tracking-wide text-emerald-800">
                <Check className="h-3 w-3" />
                Active
              </span>
            )}
            {membership.membership_status === "expired" && (
              <span className="rounded-full border border-red-200 bg-red-50 px-2 py-0.5 text-[11px] font-semibold text-red-700">
                Expired
              </span>
            )}
            {membership.membership_expires_at && (
              <span className="text-xs font-medium text-stone-700">
                {membership.membership_status === "expired" ? "Expired on " : "Valid until "}
                <strong>
                  {new Date(membership.membership_expires_at).toLocaleDateString("en-IN", {
                    day: "2-digit",
                    month: "short",
                    year: "numeric",
                  })}
                </strong>
              </span>
            )}
          </div>
          {!isPurchaser && (
            <span className="text-xs font-medium text-stone-500">
              Read-only view for {user.role} accounts
            </span>
          )}
        </div>
      )}

      {/* Paid-but-activating banner only (unpaid checkouts are cancelled cleanly on next Pay click) */}
      {openOrder && openOrder.payment_status === "COMPLETED" && (
        <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-amber-400 bg-amber-50 px-5 py-4 text-sm text-amber-950">
          <div className="flex items-start gap-2.5">
            <Clock className="mt-0.5 h-4 w-4 shrink-0 text-amber-700" />
            <div>
              <div className="font-semibold">Payment received — activation in progress</div>
              <div className="text-xs text-amber-900/80">
                Reference: <span className="font-mono">{openOrder.support_reference}</span>
              </div>
            </div>
          </div>
          <Link
            href={`/plans/return?order_id=${encodeURIComponent(openOrder.order_id)}`}
            className="inline-flex items-center gap-1.5 rounded-lg border border-amber-500/70 bg-white px-3 py-1.5 text-xs font-semibold text-[#480D0D] hover:bg-amber-100"
          >
            <RefreshCw className="h-3.5 w-3.5" />
            Check Status
          </Link>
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

            const isPaidActivatingOrder =
              Boolean(openOrder && openOrder.payment_status === "COMPLETED");
            const isSamePaidOrder =
              isPaidActivatingOrder &&
              openOrder?.plan_slug === plan.slug &&
              openOrder?.billing_cycle === billing;
            const isCurrentActivePaid = activePaidPlan !== null && paidSlug === activePaidPlan;
            const isBlockedSwitch =
              activePaidPlan !== null && paidSlug !== null && activePaidPlan !== paidSlug;
            const activeExpiryLabel = membership?.membership_expires_at
              ? new Date(membership.membership_expires_at).toLocaleDateString("en-IN", {
                  day: "2-digit",
                  month: "short",
                  year: "numeric",
                })
              : null;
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
                    {isCurrentActivePaid ? (
                      <span className="inline-flex items-center gap-1 rounded-full border border-emerald-300 bg-emerald-100 px-2.5 py-0.5 text-[11px] font-bold uppercase tracking-wide text-emerald-800">
                        <Check className="h-3 w-3" />
                        Active
                      </span>
                    ) : !isPremium ? (
                      <span
                        className={`inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-[11px] font-semibold uppercase tracking-wide ${badge.className}`}
                      >
                        {badge.label}
                      </span>
                    ) : null}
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
                  ) : isCurrentActivePaid ? (
                    <div className="inline-flex w-full items-center justify-center gap-2 rounded-xl border border-emerald-300 bg-emerald-50 px-4 py-2.5 text-sm font-semibold text-emerald-800">
                      <Check className="h-4 w-4 text-emerald-700" />
                      <span>
                        Active{activeExpiryLabel ? ` until ${activeExpiryLabel}` : ""}
                      </span>
                    </div>
                  ) : isBlockedSwitch ? (
                    <div className="rounded-xl border border-stone-200 bg-stone-100 px-3 py-2 text-center text-xs font-medium text-stone-600">
                      {activeExpiryLabel
                        ? `Available after ${activeExpiryLabel}`
                        : "Available after current plan expires"}
                    </div>
                  ) : isSamePaidOrder && openOrder ? (
                    <Link
                      href={`/plans/return?order_id=${encodeURIComponent(openOrder.order_id)}`}
                      className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-amber-600 px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-amber-700"
                    >
                      View Activation Status
                    </Link>
                  ) : isPaidActivatingOrder ? (
                    <div className="rounded-xl border border-amber-200 bg-amber-50 px-3 py-2 text-center text-xs font-medium text-amber-900">
                      Payment received — activating membership
                    </div>
                  ) : !membership?.checkout_enabled ? (
                    <div className="space-y-1.5">
                      <button
                        type="button"
                        disabled
                        className="inline-flex w-full cursor-not-allowed items-center justify-center gap-2 rounded-xl bg-stone-200 px-4 py-2.5 text-sm font-semibold text-stone-500"
                      >
                        <CreditCard className="h-4 w-4" />
                        {`Enroll — ${formatInr(activePrice)} (${durationDays} days)`}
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
                      onClick={() => openCouponPrompt(plan)}
                      className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-[#5F1218] to-[#7C2D12] px-4 py-2.5 text-sm font-semibold text-[#F3D37A] shadow-sm transition hover:from-[#430A0E] hover:to-[#5F1218] disabled:opacity-60"
                    >
                      {isBusy ? (
                        <>
                          <Loader2 className="h-4 w-4 animate-spin" />
                          Opening checkout...
                        </>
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

      {/* Two-step Coupon Popup Modal */}
      {couponModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4 backdrop-blur-sm">
          <div
            role="dialog"
            aria-modal="true"
            className="w-full max-w-md rounded-2xl border-[1.5px] border-amber-500/85 bg-[#FFFCF7] p-6 shadow-2xl"
          >
            <div className="flex items-start justify-between gap-2">
              <div className="flex items-center gap-2">
                <Tag className="h-5 w-5 text-[#7C2D12]" />
                <h3 className="text-base font-bold text-[#480D0D]">
                  {couponModal.step === "ask"
                    ? "Add Coupon for Discount?"
                    : "Enter Coupon Code"}
                </h3>
              </div>
              <button
                type="button"
                onClick={() => setCouponModal(null)}
                className="rounded-lg p-1 text-stone-400 hover:bg-stone-100 hover:text-stone-700"
              >
                <X className="h-4 w-4" />
              </button>
            </div>

            {couponModal.step === "ask" ? (
              <div className="mt-3 space-y-4">
                <p className="text-sm text-stone-700">
                  Do you have a discount coupon for{" "}
                  <strong className="text-[#480D0D]">{couponModal.plan.name}</strong> (
                  {billing === "yearly" ? "Yearly • 365 days" : "Monthly • 30 days"} —{" "}
                  <strong>
                    {formatInr(
                      billing === "yearly"
                        ? couponModal.plan.yearly_price
                        : couponModal.plan.monthly_price
                    )}
                  </strong>
                  )?
                </p>
                <div className="flex flex-wrap justify-end gap-2.5 pt-1">
                  <button
                    type="button"
                    onClick={() => handleProceedWithCoupon()}
                    className="rounded-xl border border-stone-300 bg-white px-4 py-2.5 text-sm font-semibold text-stone-700 transition hover:bg-stone-50"
                  >
                    No, Go to Payment
                  </button>
                  <button
                    type="button"
                    onClick={() => {
                      setCouponError(null);
                      setCouponModal((cur) => (cur ? { ...cur, step: "apply" } : null));
                    }}
                    className="inline-flex items-center gap-1.5 rounded-xl bg-gradient-to-r from-[#5F1218] to-[#7C2D12] px-5 py-2.5 text-sm font-semibold text-[#F3D37A] shadow-sm transition hover:from-[#430A0E] hover:to-[#5F1218]"
                  >
                    <Tag className="h-4 w-4" />
                    Yes, Add Coupon
                  </button>
                </div>
              </div>
            ) : (
              <div className="mt-3 space-y-4">
                <form onSubmit={handleApplyCoupon} className="space-y-3">
                  <div>
                    <label className="block text-xs font-semibold text-stone-700">
                      Paste or type your coupon token
                    </label>
                    <div className="mt-1.5 flex gap-2">
                      <input
                        type="text"
                        value={couponInput}
                        onChange={(e) => {
                          setCouponInput(e.target.value.toUpperCase());
                          setCouponError(null);
                          setAppliedCoupon(null);
                        }}
                        maxLength={20}
                        placeholder="e.g. VJSPAB12"
                        className="w-full rounded-xl border border-stone-300 bg-white px-3 py-2 font-mono text-sm uppercase text-stone-900 placeholder:font-sans placeholder:normal-case focus:border-amber-500 focus:outline-none focus:ring-2 focus:ring-amber-200"
                        autoFocus
                      />
                      <button
                        type="submit"
                        disabled={couponChecking}
                        className="inline-flex shrink-0 items-center gap-1.5 rounded-xl border border-amber-500/80 bg-amber-100 px-4 py-2 text-xs font-bold text-[#480D0D] transition hover:bg-amber-200 disabled:opacity-60"
                      >
                        {couponChecking ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : null}
                        Apply
                      </button>
                    </div>
                  </div>
                  {couponError && (
                    <div className="rounded-xl border border-red-200 bg-red-50 px-3 py-2 text-xs font-medium text-red-700">
                      {couponError}
                    </div>
                  )}
                </form>

                {appliedCoupon && (
                  <div className="space-y-2 rounded-xl border border-emerald-300 bg-emerald-50/80 p-4 text-sm">
                    <div className="flex items-center justify-between text-xs font-semibold text-emerald-900">
                      <span>Coupon Applied ({appliedCoupon.code})</span>
                      <span className="rounded-full bg-emerald-600 px-2.5 py-0.5 text-[11px] font-bold text-white">
                        You Save ₹{appliedCoupon.discount_amount_rupees}
                      </span>
                    </div>
                    <div className="flex items-center justify-between text-xs text-stone-700">
                      <span>Original Amount</span>
                      <span className="line-through">₹{appliedCoupon.original_amount_rupees}</span>
                    </div>
                    <div className="flex items-center justify-between text-xs text-emerald-800">
                      <span>Discount</span>
                      <span className="font-semibold">- ₹{appliedCoupon.discount_amount_rupees}</span>
                    </div>
                    <div className="flex items-center justify-between border-t border-emerald-200 pt-2 text-base font-bold text-[#480D0D]">
                      <span>Payable Amount</span>
                      <span className="text-emerald-800">
                        {appliedCoupon.is_free_checkout
                          ? `FREE (${appliedCoupon.duration_days} days)`
                          : `₹${appliedCoupon.final_amount_rupees}`}
                      </span>
                    </div>
                  </div>
                )}

                <div className="flex flex-wrap items-center justify-between gap-2 pt-1">
                  <button
                    type="button"
                    onClick={() => {
                      setCouponError(null);
                      setAppliedCoupon(null);
                      setCouponModal((cur) => (cur ? { ...cur, step: "ask" } : null));
                    }}
                    className="rounded-xl border border-stone-200 bg-white px-3.5 py-2 text-xs font-semibold text-stone-600 hover:bg-stone-50"
                  >
                    Back
                  </button>
                  <button
                    type="button"
                    disabled={!appliedCoupon}
                    onClick={() =>
                      appliedCoupon && handleProceedWithCoupon(appliedCoupon.code)
                    }
                    className="rounded-xl bg-gradient-to-r from-[#5F1218] to-[#7C2D12] px-5 py-2.5 text-sm font-semibold text-[#F3D37A] shadow-sm transition hover:from-[#430A0E] hover:to-[#5F1218] disabled:cursor-not-allowed disabled:opacity-50"
                  >
                    {appliedCoupon?.is_free_checkout
                      ? "Activate Free Plan"
                      : appliedCoupon
                        ? `Proceed to Payment (₹${appliedCoupon.final_amount_rupees})`
                        : "Proceed to Payment"}
                  </button>
                </div>
              </div>
            )}
          </div>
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

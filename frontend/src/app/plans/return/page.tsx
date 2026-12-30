"use client";

import { Suspense, useCallback, useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import {
  AlertTriangle,
  ArrowLeft,
  CheckCircle2,
  Clock,
  Loader2,
  RefreshCw,
  ShieldAlert,
  XCircle,
} from "lucide-react";
import { api, ApiError } from "@/lib/api";
import { clearCheckoutRequestId } from "@/lib/cashfree";
import type { PaymentOrderSummary } from "@/types";

const MAX_POLL_ATTEMPTS = 8;
const POLL_INTERVAL_MS = 4000;

function PaymentReturnContent() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const orderId = (searchParams.get("order_id") || "").trim();

  const [order, setOrder] = useState<PaymentOrderSummary | null>(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [cancelling, setCancelling] = useState(false);
  const [unauthenticated, setUnauthenticated] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const pollCountRef = useRef(0);

  const loadLocalOrder = useCallback(async () => {
    if (!orderId) {
      setError("Missing order reference.");
      setLoading(false);
      return null;
    }
    try {
      const data = await api.getPaymentOrder(orderId);
      setOrder(data);
      setUnauthenticated(false);
      setError(null);
      if (data.fulfillment_status === "COMPLETED" || data.fulfillment_status === "NEEDS_REVIEW") {
        clearCheckoutRequestId(`${data.plan_slug}_${data.billing_cycle}`);
      }
      return data;
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) {
        setUnauthenticated(true);
        return null;
      }
      setError(err instanceof ApiError ? err.message : "Unable to load payment status.");
      return null;
    } finally {
      setLoading(false);
    }
  }, [orderId]);

  const handleRefreshFromProvider = useCallback(async () => {
    if (!orderId) return null;
    setRefreshing(true);
    setError(null);
    try {
      const data = await api.refreshPaymentOrder(orderId);
      setOrder(data);
      if (data.fulfillment_status === "COMPLETED" || data.fulfillment_status === "NEEDS_REVIEW") {
        clearCheckoutRequestId(`${data.plan_slug}_${data.billing_cycle}`);
      }
      return data;
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) {
        setUnauthenticated(true);
        return null;
      }
      setError(err instanceof ApiError ? err.message : "Could not refresh payment status.");
      return null;
    } finally {
      setRefreshing(false);
    }
  }, [orderId]);

  const handleCancelOrder = useCallback(
    async (redirectToPlans = false) => {
      if (!orderId) return;
      setCancelling(true);
      setError(null);
      try {
        const cancelled = await api.cancelPaymentOrder(orderId);
        setOrder(cancelled);
        clearCheckoutRequestId(`${cancelled.plan_slug}_${cancelled.billing_cycle}`);
        if (cancelled.payment_status === "COMPLETED" || cancelled.fulfillment_status === "COMPLETED") {
          return;
        }
        if (redirectToPlans) {
          router.push("/plans");
        }
      } catch (err) {
        if (err instanceof ApiError && err.status === 401) {
          setUnauthenticated(true);
          return;
        }
        setError(err instanceof ApiError ? err.message : "Could not cancel checkout.");
      } finally {
        setCancelling(false);
      }
    },
    [orderId, router]
  );

  useEffect(() => {
    let active = true;
    let timer: ReturnType<typeof setTimeout> | null = null;

    const run = async () => {
      let current = await loadLocalOrder();
      if (!active || !current) return;

      // On first visit after Cashfree redirect, verify once with the gateway.
      if (pollCountRef.current === 0 && current.payment_status === "PENDING") {
        pollCountRef.current += 1;
        const refreshed = await handleRefreshFromProvider();
        if (!active) return;
        if (refreshed) {
          current = refreshed;
          // If the user cancelled/dropped out of Cashfree, cancel locally immediately so no resume state stays behind.
          const attemptStatus = (refreshed.latest_attempt_status || "").toUpperCase();
          if (
            refreshed.payment_status === "PENDING" &&
            refreshed.open_checkout &&
            (attemptStatus === "USER_DROPPED" || attemptStatus === "CANCELLED" || attemptStatus === "FAILED")
          ) {
            await handleCancelOrder(false);
            return;
          }
        }
      }

      const scheduleNext = (latest: PaymentOrderSummary | null) => {
        if (!active || !latest) return;
        const isTerminal =
          latest.fulfillment_status === "COMPLETED" ||
          latest.fulfillment_status === "NEEDS_REVIEW" ||
          latest.payment_status === "EXPIRED" ||
          latest.payment_status === "CANCELLED" ||
          (latest.payment_status === "FAILED" && !latest.open_checkout);
        if (!isTerminal && pollCountRef.current < MAX_POLL_ATTEMPTS) {
          pollCountRef.current += 1;
          timer = setTimeout(async () => {
            const nextData = await loadLocalOrder();
            scheduleNext(nextData);
          }, POLL_INTERVAL_MS);
        }
      };

      scheduleNext(current);
    };

    run();
    return () => {
      active = false;
      if (timer) clearTimeout(timer);
    };
  }, [loadLocalOrder, handleRefreshFromProvider, handleCancelOrder]);

  if (unauthenticated) {
    const nextUrl = `/plans/return?order_id=${encodeURIComponent(orderId)}`;
    return (
      <div className="mx-auto max-w-md rounded-2xl border-[1.5px] border-amber-500/80 bg-white/90 p-7 text-center shadow-lg">
        <ShieldAlert className="mx-auto h-10 w-10 text-amber-700" />
        <h1 className="mt-3 text-lg font-bold text-[#480D0D]">Sign In to View Payment Status</h1>
        <p className="mt-2 text-sm text-stone-600">
          Your session expired during checkout. Sign back in to securely verify order{" "}
          <span className="font-mono text-xs">{orderId}</span>.
        </p>
        <button
          type="button"
          onClick={() => router.push(`/login?reason=session_expired&next=${encodeURIComponent(nextUrl)}`)}
          className="mt-5 inline-flex items-center justify-center rounded-xl bg-[#5F1218] px-5 py-2.5 text-sm font-semibold text-[#F3D37A] hover:bg-[#430A0E]"
        >
          Sign In &amp; Return Here
        </button>
      </div>
    );
  }

  if (loading) {
    return (
      <div className="mx-auto max-w-md rounded-2xl border-[1.5px] border-amber-500/80 bg-white/90 p-8 text-center shadow-lg">
        <Loader2 className="mx-auto h-8 w-8 animate-spin text-amber-700" />
        <p className="mt-3 text-sm font-medium text-stone-700">Checking your payment status…</p>
      </div>
    );
  }

  if (!order) {
    return (
      <div className="mx-auto max-w-md rounded-2xl border border-red-200 bg-white p-7 text-center shadow-lg">
        <XCircle className="mx-auto h-10 w-10 text-red-600" />
        <h1 className="mt-3 text-lg font-bold text-stone-900">Unable to Verify Payment</h1>
        <p className="mt-2 text-sm text-stone-600">{error || "Order not found."}</p>
        <Link
          href="/plans"
          className="mt-5 inline-flex items-center gap-1.5 rounded-xl bg-[#5F1218] px-5 py-2.5 text-sm font-semibold text-[#F3D37A]"
        >
          <ArrowLeft className="h-4 w-4" />
          Back to Plans
        </Link>
      </div>
    );
  }

  // Strictly distinguish payment capture from membership activation.
  const isActivated =
    order.payment_status === "COMPLETED" && order.fulfillment_status === "COMPLETED";
  const isUnderReview = order.fulfillment_status === "NEEDS_REVIEW";
  const isPaidActivating =
    order.payment_status === "COMPLETED" &&
    !isActivated &&
    !isUnderReview;
  const isClosedOrFailed =
    order.payment_status === "FAILED" ||
    order.payment_status === "EXPIRED" ||
    order.payment_status === "CANCELLED";

  return (
    <div className="mx-auto max-w-lg rounded-2xl border-[1.5px] border-amber-500/85 bg-white/95 p-7 shadow-xl backdrop-blur-md">
      {isActivated ? (
        <div className="text-center">
          <CheckCircle2 className="mx-auto h-12 w-12 text-emerald-600" />
          <h1 className="mt-3 text-xl font-bold text-[#480D0D]">Membership Active</h1>
          <p className="mt-1.5 text-sm text-stone-700">
            <strong>{order.plan_name}</strong> ({order.duration_days} days) is now active.
          </p>
          {order.membership_expires_at_after && (
            <p className="mt-1 text-xs font-semibold text-emerald-800">
              Valid until{" "}
              {new Date(order.membership_expires_at_after).toLocaleDateString("en-IN", {
                day: "2-digit",
                month: "short",
                year: "numeric",
              })}
            </p>
          )}
        </div>
      ) : isUnderReview ? (
        <div className="text-center">
          <AlertTriangle className="mx-auto h-12 w-12 text-amber-600" />
          <h1 className="mt-3 text-xl font-bold text-[#480D0D]">Payment Received — Under Review</h1>
          <p className="mt-2 text-sm text-stone-700">
            Your payment was received, but activation requires administrator review before updating your membership.
          </p>
          <p className="mt-2 rounded-xl border border-amber-200 bg-amber-50 px-3 py-2 text-xs text-amber-950">
            Support Reference: <strong className="font-mono">{order.support_reference}</strong>
          </p>
        </div>
      ) : isPaidActivating ? (
        <div className="text-center">
          <Loader2 className="mx-auto h-12 w-12 animate-spin text-amber-700" />
          <h1 className="mt-3 text-xl font-bold text-[#480D0D]">
            Payment Received — Activating Membership
          </h1>
          <p className="mt-2 text-sm text-stone-700">
            We confirmed your payment of ₹{order.amount_rupees}. Do <strong>not</strong> pay again—we are finalizing your{" "}
            <strong>{order.plan_name}</strong> activation automatically.
          </p>
        </div>
      ) : isClosedOrFailed ? (
        <div className="text-center">
          <XCircle className="mx-auto h-12 w-12 text-red-600" />
          <h1 className="mt-3 text-xl font-bold text-[#480D0D]">
            {order.payment_status === "EXPIRED"
              ? "Checkout Expired"
              : order.payment_status === "CANCELLED"
                ? "Checkout Closed"
                : "Payment Attempt Failed"}
          </h1>
          <p className="mt-2 text-sm text-stone-600">
            {order.failure_reason || "No completed payment was confirmed for this checkout."}
          </p>
        </div>
      ) : (
        <div className="text-center">
          <Clock className="mx-auto h-12 w-12 text-amber-700" />
          <h1 className="mt-3 text-xl font-bold text-[#480D0D]">Awaiting Payment Confirmation</h1>
          <p className="mt-2 text-sm text-stone-600">
            We have not received final confirmation from Cashfree yet. You can refresh status or cancel this checkout to start a new payment.
          </p>
        </div>
      )}

      {/* Order summary */}
      <div className="mt-5 space-y-1.5 rounded-xl border border-stone-200 bg-[#FAF8F4] px-4 py-3 text-xs text-stone-700">
        <div className="flex justify-between">
          <span>Order Reference</span>
          <span className="font-mono font-semibold text-stone-900">{order.support_reference}</span>
        </div>
        <div className="flex justify-between">
          <span>Plan</span>
          <span className="font-semibold text-stone-900">
            {order.plan_name} ({order.billing_cycle})
          </span>
        </div>
        <div className="flex justify-between">
          <span>Amount</span>
          <span className="font-semibold text-stone-900">
            ₹{order.amount_rupees} {order.currency}
          </span>
        </div>
        <div className="flex justify-between">
          <span>Environment</span>
          <span className="font-semibold uppercase text-stone-700">{order.gateway_environment}</span>
        </div>
      </div>

      {error && (
        <div role="alert" className="mt-4 rounded-xl border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-800">
          {error}
        </div>
      )}

      <div className="mt-6 flex flex-wrap items-center justify-center gap-2.5">
        {!isActivated && !isUnderReview && (
          <button
            type="button"
            disabled={refreshing}
            onClick={handleRefreshFromProvider}
            className="inline-flex items-center gap-1.5 rounded-xl border border-amber-500/70 bg-white px-4 py-2 text-xs font-semibold text-[#480D0D] hover:bg-amber-50 disabled:opacity-60"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${refreshing ? "animate-spin" : ""}`} />
            {refreshing ? "Refreshing…" : "Refresh Status"}
          </button>
        )}

        {!isActivated &&
          !isUnderReview &&
          order.payment_status !== "COMPLETED" &&
          order.open_checkout && (
            <button
              type="button"
              disabled={cancelling}
              onClick={() => handleCancelOrder(true)}
              className="inline-flex items-center gap-1.5 rounded-xl bg-[#5F1218] px-4 py-2 text-xs font-semibold text-[#F3D37A] hover:bg-[#430A0E] disabled:opacity-60"
            >
              {cancelling ? "Cancelling…" : "Cancel & Pay Again"}
            </button>
          )}

        {isClosedOrFailed ? (
          <Link
            href="/plans"
            className="inline-flex items-center gap-1.5 rounded-xl bg-[#5F1218] px-4 py-2 text-xs font-semibold text-[#F3D37A] hover:bg-[#430A0E]"
          >
            Pay Again
          </Link>
        ) : (
          <Link
            href="/plans"
            className="inline-flex items-center gap-1.5 rounded-xl bg-stone-100 px-4 py-2 text-xs font-semibold text-stone-800 hover:bg-stone-200"
          >
            <ArrowLeft className="h-3.5 w-3.5" />
            Back to Plans
          </Link>
        )}
        {isActivated && (
          <Link
            href="/dashboard"
            className="inline-flex items-center gap-1.5 rounded-xl bg-[#5F1218] px-4 py-2 text-xs font-semibold text-[#F3D37A] hover:bg-[#430A0E]"
          >
            Go to Dashboard
          </Link>
        )}
      </div>
    </div>
  );
}

export default function PaymentReturnPage() {
  return (
    <div
      className="flex min-h-screen items-center justify-center px-4 py-10"
      style={{
        background:
          "radial-gradient(circle at 18% 18%, rgba(244, 197, 66, 0.08) 0%, transparent 45%), linear-gradient(180deg, #FFFFFF 0%, #FDFBF5 55%, #FAF4E6 100%)",
      }}
    >
      <Suspense
        fallback={
          <div className="rounded-xl border border-stone-200 bg-white px-6 py-4 text-sm text-stone-600 shadow-sm">
            Loading payment status…
          </div>
        }
      >
        <PaymentReturnContent />
      </Suspense>
    </div>
  );
}

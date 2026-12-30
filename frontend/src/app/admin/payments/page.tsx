"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import {
  AlertTriangle,
  CheckCircle2,
  Clock,
  IndianRupee,
  Loader2,
  Receipt,
  RefreshCw,
  Search,
  XCircle,
} from "lucide-react";
import { AdminShell } from "@/components/AdminShell";
import { api, ApiError } from "@/lib/api";
import type { AdminPaymentOrderItem } from "@/types";

type HistoryFilter = "all" | "paid" | "pending" | "cancelled_failed" | "needs_review";

function formatDate(iso: string | null | undefined): string {
  if (!iso) return "—";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return "—";
  return d.toLocaleDateString("en-IN", {
    day: "2-digit",
    month: "short",
    year: "numeric",
  });
}

function formatDateTime(iso: string | null | undefined): string {
  if (!iso) return "—";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return "—";
  return d.toLocaleString("en-IN", {
    day: "2-digit",
    month: "short",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

function getValidityStart(order: AdminPaymentOrderItem): string | null {
  if (order.payment_status !== "COMPLETED") return null;
  if (order.membership_expires_at_before) {
    const before = new Date(order.membership_expires_at_before).getTime();
    const applied = order.applied_at ? new Date(order.applied_at).getTime() : 0;
    if (before > applied) return order.membership_expires_at_before;
  }
  return order.applied_at || order.created_at;
}

function PaymentBadge({ order }: { order: AdminPaymentOrderItem }) {
  if (order.fulfillment_status === "NEEDS_REVIEW") {
    return (
      <span className="inline-flex items-center gap-1 rounded-full border border-amber-300 bg-amber-50 px-2.5 py-0.5 text-[11px] font-semibold text-amber-900">
        <AlertTriangle className="h-3 w-3" />
        Needs Review
      </span>
    );
  }
  if (order.payment_status === "COMPLETED") {
    if (order.fulfillment_status === "COMPLETED") {
      return (
        <span className="inline-flex items-center gap-1 rounded-full border border-emerald-200 bg-emerald-50 px-2.5 py-0.5 text-[11px] font-semibold text-emerald-800">
          <CheckCircle2 className="h-3 w-3" />
          Paid &amp; Active
        </span>
      );
    }
    return (
      <span className="inline-flex items-center gap-1 rounded-full border border-indigo-200 bg-indigo-50 px-2.5 py-0.5 text-[11px] font-semibold text-indigo-800">
        <Clock className="h-3 w-3" />
        Paid — Activating
      </span>
    );
  }
  if (order.payment_status === "PENDING") {
    return (
      <span className="inline-flex items-center gap-1 rounded-full border border-amber-200 bg-amber-50 px-2.5 py-0.5 text-[11px] font-semibold text-amber-800">
        <Clock className="h-3 w-3" />
        Pending
      </span>
    );
  }
  return (
    <span className="inline-flex items-center gap-1 rounded-full border border-stone-300 bg-stone-100 px-2.5 py-0.5 text-[11px] font-semibold text-stone-700">
      <XCircle className="h-3 w-3" />
      {order.payment_status === "CANCELLED"
        ? "Cancelled"
        : order.payment_status === "EXPIRED"
          ? "Expired"
          : "Failed"}
    </span>
  );
}

function AdminPaymentsContent() {
  const [orders, setOrders] = useState<AdminPaymentOrderItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [reconcilingId, setReconcilingId] = useState<string | null>(null);
  const [filter, setFilter] = useState<HistoryFilter>("all");
  const [search, setSearch] = useState("");
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadOrders = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const list = await api.listAdminPaymentOrders("all", "all");
      setOrders(list);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to load payment history.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadOrders();
  }, [loadOrders]);

  useEffect(() => {
    if (!message) return;
    const t = setTimeout(() => setMessage(null), 5000);
    return () => clearTimeout(t);
  }, [message]);

  const handleReconcile = async (orderId: string) => {
    setReconcilingId(orderId);
    setError(null);
    setMessage(null);
    try {
      const updated = await api.reconcileAdminPaymentOrder(orderId);
      setOrders((prev) => prev.map((o) => (o.order_id === orderId ? updated : o)));
      setMessage(`Order '${orderId}' checked (${updated.payment_status} / ${updated.fulfillment_status}).`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to verify order.");
    } finally {
      setReconcilingId(null);
    }
  };

  const stats = useMemo(() => {
    let paidCount = 0;
    let totalPaise = 0;
    let pendingCount = 0;
    let reviewCount = 0;
    for (const o of orders) {
      if (o.payment_status === "COMPLETED") {
        paidCount += 1;
        totalPaise += o.amount_paise;
      } else if (o.payment_status === "PENDING") {
        pendingCount += 1;
      }
      if (o.fulfillment_status === "NEEDS_REVIEW") {
        reviewCount += 1;
      }
    }
    return {
      paidCount,
      totalRupees: totalPaise / 100,
      pendingCount,
      reviewCount,
    };
  }, [orders]);

  const filteredOrders = useMemo(() => {
    const q = search.trim().toLowerCase();
    return orders.filter((o) => {
      if (filter === "paid" && o.payment_status !== "COMPLETED") return false;
      if (filter === "pending" && o.payment_status !== "PENDING") return false;
      if (
        filter === "cancelled_failed" &&
        !["CANCELLED", "FAILED", "EXPIRED"].includes(o.payment_status)
      ) {
        return false;
      }
      if (filter === "needs_review" && o.fulfillment_status !== "NEEDS_REVIEW") return false;
      if (!q) return true;
      return (
        o.user_name.toLowerCase().includes(q) ||
        o.user_email.toLowerCase().includes(q) ||
        o.user_mobile.toLowerCase().includes(q) ||
        o.plan_name.toLowerCase().includes(q) ||
        o.order_id.toLowerCase().includes(q)
      );
    });
  }, [orders, filter, search]);

  return (
    <div className="space-y-5">
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border-[1.5px] border-amber-500/80 bg-white/80 p-5 shadow-sm backdrop-blur-md">
        <div>
          <div className="flex items-center gap-2">
            <Receipt className="h-5 w-5 text-[#701414]" />
            <h1 className="text-lg font-bold text-[#480D0D]">Payment History</h1>
          </div>
          <p className="mt-0.5 text-sm text-stone-600">
            Track who paid, how much, which plan, and the membership validity period.
          </p>
        </div>
        <button
          type="button"
          onClick={loadOrders}
          disabled={loading}
          className="inline-flex items-center gap-1.5 rounded-xl border border-amber-400/70 bg-amber-50 px-3.5 py-2 text-xs font-semibold text-[#480D0D] transition hover:bg-amber-100 disabled:opacity-60"
        >
          <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
          Refresh
        </button>
      </div>

      {/* Summary cards */}
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <div className="rounded-2xl border border-emerald-200 bg-white/85 p-4 shadow-sm">
          <div className="text-xs font-semibold uppercase tracking-wide text-emerald-700">Paid Payments</div>
          <div className="mt-1 text-2xl font-bold text-[#480D0D]">{stats.paidCount}</div>
        </div>
        <div className="rounded-2xl border border-amber-300 bg-white/85 p-4 shadow-sm">
          <div className="text-xs font-semibold uppercase tracking-wide text-amber-800">Total Collected</div>
          <div className="mt-1 flex items-center gap-1 text-2xl font-bold text-[#480D0D]">
            <IndianRupee className="h-5 w-5 text-amber-700" />
            {stats.totalRupees.toLocaleString("en-IN", { minimumFractionDigits: 0, maximumFractionDigits: 2 })}
          </div>
        </div>
        <div className="rounded-2xl border border-stone-200 bg-white/85 p-4 shadow-sm">
          <div className="text-xs font-semibold uppercase tracking-wide text-stone-600">Pending</div>
          <div className="mt-1 text-2xl font-bold text-[#480D0D]">{stats.pendingCount}</div>
        </div>
        <div className="rounded-2xl border border-amber-200 bg-white/85 p-4 shadow-sm">
          <div className="text-xs font-semibold uppercase tracking-wide text-amber-700">Needs Review</div>
          <div className="mt-1 text-2xl font-bold text-[#480D0D]">{stats.reviewCount}</div>
        </div>
      </div>

      {message && (
        <div className="flex items-center gap-2 rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-900">
          <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-700" />
          <span>{message}</span>
        </div>
      )}
      {error && (
        <div role="alert" className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800">
          {error}
        </div>
      )}

      {/* Filter & Search bar */}
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-amber-500/50 bg-white/75 px-4 py-3 shadow-sm backdrop-blur-md">
        <div className="flex flex-wrap items-center gap-1.5">
          {(
            [
              ["all", "All"],
              ["paid", "Paid"],
              ["pending", "Pending"],
              ["cancelled_failed", "Cancelled / Failed"],
              ["needs_review", "Needs Review"],
            ] as const
          ).map(([key, label]) => (
            <button
              key={key}
              type="button"
              onClick={() => setFilter(key)}
              className={`rounded-xl px-3 py-1.5 text-xs font-semibold transition ${
                filter === key
                  ? "bg-[#701414] text-white"
                  : "border border-stone-200 bg-white text-stone-700 hover:bg-amber-50"
              }`}
            >
              {label}
            </button>
          ))}
        </div>

        <div className="relative w-full sm:w-72">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-amber-700/75" />
          <input
            type="search"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search name, email, plan, order…"
            className="w-full rounded-xl border border-stone-200 bg-white py-2 pl-9 pr-3 text-sm text-stone-900 placeholder:text-stone-400 focus:border-amber-400 focus:outline-none focus:ring-2 focus:ring-amber-200"
          />
        </div>
      </div>

      {/* Table */}
      <section className="overflow-hidden rounded-2xl border-[1.5px] border-amber-500/70 bg-white/85 shadow-sm backdrop-blur-md">
        {loading ? (
          <div className="flex justify-center py-14">
            <Loader2 className="h-7 w-7 animate-spin text-amber-700" />
          </div>
        ) : filteredOrders.length === 0 ? (
          <div className="py-12 text-center text-sm text-stone-600">
            No payment records found matching this filter.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-amber-200/70 text-left text-sm">
              <thead className="bg-[#FFF9EB] text-xs font-bold uppercase tracking-wider text-[#5F1218]">
                <tr>
                  <th className="px-4 py-3">User</th>
                  <th className="px-4 py-3">Plan</th>
                  <th className="px-4 py-3">Amount</th>
                  <th className="px-4 py-3">Valid From → Till</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3">Order &amp; Date</th>
                  <th className="px-4 py-3 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-stone-100">
                {filteredOrders.map((order) => {
                  const validFrom = getValidityStart(order);
                  const validTill = order.membership_expires_at_after;
                  return (
                    <tr key={order.order_id} className="transition hover:bg-amber-50/40">
                      <td className="px-4 py-3 align-top">
                        <div className="font-semibold text-[#480D0D]">
                          {order.user_name || "Unknown User"}
                        </div>
                        <div className="text-xs text-stone-600">{order.user_email || order.user_id}</div>
                        {order.user_mobile && (
                          <div className="text-xs text-stone-500">{order.user_mobile}</div>
                        )}
                      </td>
                      <td className="px-4 py-3 align-top">
                        <div className="font-semibold text-stone-900">{order.plan_name}</div>
                        <div className="text-xs capitalize text-stone-600">
                          {order.billing_cycle} • {order.duration_days} days
                        </div>
                      </td>
                      <td className="px-4 py-3 align-top whitespace-nowrap">
                        <div className="font-bold text-[#480D0D]">₹{order.amount_rupees}</div>
                        <div className="text-[11px] uppercase text-stone-500">
                          {order.currency} • {order.gateway_environment}
                        </div>
                      </td>
                      <td className="px-4 py-3 align-top whitespace-nowrap">
                        {validFrom && validTill ? (
                          <div className="text-xs">
                            <span className="font-medium text-stone-700">{formatDate(validFrom)}</span>
                            <span className="mx-1.5 text-amber-700">→</span>
                            <span className="font-bold text-emerald-800">{formatDate(validTill)}</span>
                          </div>
                        ) : (
                          <span className="text-xs text-stone-400">—</span>
                        )}
                      </td>
                      <td className="px-4 py-3 align-top">
                        <PaymentBadge order={order} />
                        {order.review_reason && (
                          <div className="mt-1 max-w-[180px] text-[11px] text-amber-800">
                            {order.review_reason}
                          </div>
                        )}
                      </td>
                      <td className="px-4 py-3 align-top whitespace-nowrap">
                        <div className="font-mono text-xs text-stone-800">{order.order_id}</div>
                        <div className="text-[11px] text-stone-500">
                          {formatDateTime(order.applied_at || order.created_at)}
                        </div>
                      </td>
                      <td className="px-4 py-3 text-right align-top">
                        {order.fulfillment_status !== "COMPLETED" &&
                          order.payment_status !== "CANCELLED" && (
                            <button
                              type="button"
                              disabled={reconcilingId === order.order_id}
                              onClick={() => handleReconcile(order.order_id)}
                              className="inline-flex items-center gap-1 rounded-lg border border-amber-400/70 bg-white px-2.5 py-1 text-xs font-semibold text-[#480D0D] hover:bg-amber-50 disabled:opacity-60"
                            >
                              <RefreshCw
                                className={`h-3 w-3 ${reconcilingId === order.order_id ? "animate-spin" : ""}`}
                              />
                              Verify
                            </button>
                          )}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  );
}

export default function AdminPaymentsPage() {
  return <AdminShell>{() => <AdminPaymentsContent />}</AdminShell>;
}

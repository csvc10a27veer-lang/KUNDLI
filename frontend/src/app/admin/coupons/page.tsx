"use client";

import { useCallback, useEffect, useState } from "react";
import {
  Check,
  CheckCircle2,
  Copy,
  Loader2,
  Plus,
  Power,
  Search,
  Ticket,
} from "lucide-react";
import { AdminShell } from "@/components/AdminShell";
import { api, ApiError } from "@/lib/api";
import type { CouponItem, CouponStatus, CouponTargetPlan, CouponType } from "@/types";

function getTodayIso(): string {
  const now = new Date();
  const y = now.getFullYear();
  const m = String(now.getMonth() + 1).padStart(2, "0");
  const d = String(now.getDate()).padStart(2, "0");
  return `${y}-${m}-${d}`;
}

function CouponStatusBadge({ status }: { status: CouponStatus }) {
  if (status === "active") {
    return (
      <span className="inline-flex items-center rounded-full border border-emerald-200 bg-emerald-50 px-2.5 py-0.5 text-[11px] font-semibold text-emerald-800">
        Active
      </span>
    );
  }
  if (status === "expired") {
    return (
      <span className="inline-flex items-center rounded-full border border-amber-300 bg-amber-50 px-2.5 py-0.5 text-[11px] font-semibold text-amber-800">
        Expired
      </span>
    );
  }
  return (
    <span className="inline-flex items-center rounded-full border border-stone-300 bg-stone-100 px-2.5 py-0.5 text-[11px] font-semibold text-stone-600">
      Disabled
    </span>
  );
}

function AdminCouponsContent() {
  const [coupons, setCoupons] = useState<CouponItem[]>([]);
  const [statusFilter, setStatusFilter] = useState<"all" | CouponStatus>("all");
  const [searchCode, setSearchCode] = useState("");
  const [loading, setLoading] = useState(true);
  const [copiedId, setCopiedId] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  // Create form state
  const [couponType, setCouponType] = useState<CouponType>("free_access");
  const [targetPlan, setTargetPlan] = useState<CouponTargetPlan>("personal");
  const [freeDays, setFreeDays] = useState("30");
  const [discountValue, setDiscountValue] = useState("20");
  const [codeInput, setCodeInput] = useState("");
  const [maxRedemptions, setMaxRedemptions] = useState("");
  const [expiresAt, setExpiresAt] = useState(() => {
    const dt = new Date();
    dt.setDate(dt.getDate() + 30);
    return dt.toISOString().slice(0, 10);
  });
  const [note, setNote] = useState("");
  const [creating, setCreating] = useState(false);

  // Enable / disable confirmation modal
  const [toggleTarget, setToggleTarget] = useState<CouponItem | null>(null);
  const [toggling, setToggling] = useState(false);

  const todayIso = getTodayIso();

  const loadCoupons = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const list = await api.listAdminCoupons({
        status: statusFilter,
        q: searchCode.trim(),
      });
      setCoupons(list);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to load coupons.");
    } finally {
      setLoading(false);
    }
  }, [statusFilter, searchCode]);

  useEffect(() => {
    loadCoupons();
  }, [loadCoupons]);

  const handleCouponTypeChange = (nextType: CouponType) => {
    setCouponType(nextType);
    if (nextType === "free_access" && targetPlan === "any") {
      setTargetPlan("personal");
    }
  };

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    setMessage(null);
    setError(null);

    const trimmedCode = codeInput.trim().toUpperCase();
    if (trimmedCode && !/^[A-Z0-9]{4,20}$/.test(trimmedCode)) {
      setError("Coupon code must be 4–20 letters or numbers only (or leave blank to auto-generate).");
      return;
    }

    let parsedFreeDays: number | null = null;
    let parsedDiscount: number | null = null;

    if (couponType === "free_access") {
      if (!/^\d+$/.test(freeDays.trim())) {
        setError("Free-access duration must be a whole number from 1 to 3650 days.");
        return;
      }
      parsedFreeDays = Number(freeDays.trim());
      if (parsedFreeDays < 1 || parsedFreeDays > 3650) {
        setError("Free-access duration must be between 1 and 3650 days.");
        return;
      }
      if (targetPlan !== "personal" && targetPlan !== "business") {
        setError("Free-access coupons must apply to a Basic or Premium plan.");
        return;
      }
    } else if (couponType === "percent_discount") {
      parsedDiscount = Number(discountValue);
      if (!Number.isFinite(parsedDiscount) || parsedDiscount < 1 || parsedDiscount > 100) {
        setError("Percent discount must be between 1 and 100.");
        return;
      }
    } else {
      parsedDiscount = Number(discountValue);
      if (!Number.isFinite(parsedDiscount) || parsedDiscount <= 0) {
        setError("Flat discount must be greater than zero.");
        return;
      }
    }

    let parsedMax: number | null = null;
    if (maxRedemptions.trim()) {
      if (!/^\d+$/.test(maxRedemptions.trim()) || Number(maxRedemptions.trim()) < 1) {
        setError("Maximum redemptions must be a positive whole number.");
        return;
      }
      parsedMax = Number(maxRedemptions.trim());
    }

    if (!expiresAt) {
      setError("Please select an expiry date.");
      return;
    }
    if (expiresAt < todayIso) {
      setError("Expiry date cannot be in the past.");
      return;
    }

    setCreating(true);
    try {
      const created = await api.createAdminCoupon({
        code: trimmedCode,
        coupon_type: couponType,
        target_plan: targetPlan,
        free_access_days: parsedFreeDays,
        discount_value: parsedDiscount,
        max_redemptions: parsedMax,
        expires_at: expiresAt,
        note: note.trim(),
      });
      setMessage(`Coupon '${created.code}' created successfully.`);
      setCodeInput("");
      setMaxRedemptions("");
      setNote("");
      await loadCoupons();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to create coupon.");
    } finally {
      setCreating(false);
    }
  };

  const handleCopyCode = async (coupon: CouponItem) => {
    try {
      await navigator.clipboard.writeText(coupon.code);
      setCopiedId(coupon.id);
      setTimeout(() => setCopiedId((cur) => (cur === coupon.id ? null : cur)), 1500);
    } catch {
      setError(`Could not copy '${coupon.code}' automatically.`);
    }
  };

  const handleToggleConfirm = async () => {
    if (!toggleTarget) return;
    setToggling(true);
    setMessage(null);
    setError(null);
    try {
      const updated = await api.updateAdminCouponStatus(toggleTarget.id, !toggleTarget.is_active);
      setCoupons((prev) => prev.map((c) => (c.id === updated.id ? updated : c)));
      setMessage(`Coupon '${updated.code}' has been ${updated.is_active ? "enabled" : "disabled"}.`);
      setToggleTarget(null);
      await loadCoupons();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to update coupon status.");
      setToggleTarget(null);
    } finally {
      setToggling(false);
    }
  };

  return (
    <div className="space-y-5">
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

      {/* Create Coupon Card */}
      <section className="rounded-2xl border-[1.5px] border-amber-500/80 bg-white/80 p-5 shadow-sm backdrop-blur-md">
        <div className="flex items-center gap-2">
          <Ticket className="h-5 w-5 text-[#701414]" />
          <h2 className="text-base font-bold text-[#480D0D]">Create New Coupon</h2>
        </div>

        <form onSubmit={handleCreate} className="mt-4 grid gap-4 sm:grid-cols-2 lg:grid-cols-4" noValidate>
          <div>
            <label className="block text-xs font-semibold text-stone-700">Coupon Type</label>
            <select
              value={couponType}
              onChange={(e) => handleCouponTypeChange(e.target.value as CouponType)}
              className="mt-1 w-full rounded-xl border border-stone-200 bg-white px-3 py-2 text-sm text-stone-900 focus:border-amber-400 focus:outline-none focus:ring-2 focus:ring-amber-200"
            >
              <option value="free_access">Free Access</option>
              <option value="percent_discount">Percent Discount (%)</option>
              <option value="flat_discount">Flat Discount (₹)</option>
            </select>
          </div>

          <div>
            <label className="block text-xs font-semibold text-stone-700">Target Plan</label>
            <select
              value={targetPlan}
              onChange={(e) => setTargetPlan(e.target.value as CouponTargetPlan)}
              className="mt-1 w-full rounded-xl border border-stone-200 bg-white px-3 py-2 text-sm text-stone-900 focus:border-amber-400 focus:outline-none focus:ring-2 focus:ring-amber-200"
            >
              {couponType !== "free_access" && <option value="any">Any Plan</option>}
              <option value="personal">Basic Plan</option>
              <option value="business">Premium Plan</option>
            </select>
          </div>

          {couponType === "free_access" ? (
            <div>
              <label className="block text-xs font-semibold text-stone-700">Free-Access Duration (days)</label>
              <input
                type="text"
                inputMode="numeric"
                value={freeDays}
                onChange={(e) => setFreeDays(e.target.value)}
                placeholder="1–3650"
                className="mt-1 w-full rounded-xl border border-stone-200 bg-white px-3 py-2 text-sm text-stone-900 focus:border-amber-400 focus:outline-none focus:ring-2 focus:ring-amber-200"
              />
            </div>
          ) : (
            <div>
              <label className="block text-xs font-semibold text-stone-700">
                {couponType === "percent_discount" ? "Percent Discount (1–100)" : "Flat Discount (₹ > 0)"}
              </label>
              <input
                type="number"
                step="0.01"
                value={discountValue}
                onChange={(e) => setDiscountValue(e.target.value)}
                placeholder={couponType === "percent_discount" ? "e.g. 20" : "e.g. 150"}
                className="mt-1 w-full rounded-xl border border-stone-200 bg-white px-3 py-2 text-sm text-stone-900 focus:border-amber-400 focus:outline-none focus:ring-2 focus:ring-amber-200"
              />
            </div>
          )}

          <div>
            <label className="block text-xs font-semibold text-stone-700">
              Coupon Code <span className="font-normal text-stone-400">(optional)</span>
            </label>
            <input
              type="text"
              value={codeInput}
              onChange={(e) => setCodeInput(e.target.value.toUpperCase())}
              maxLength={20}
              placeholder="Leave blank to auto-generate"
              className="mt-1 w-full rounded-xl border border-stone-200 bg-white px-3 py-2 text-sm uppercase text-stone-900 placeholder:normal-case focus:border-amber-400 focus:outline-none focus:ring-2 focus:ring-amber-200"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-stone-700">
              Max Redemptions <span className="font-normal text-stone-400">(optional)</span>
            </label>
            <input
              type="text"
              inputMode="numeric"
              value={maxRedemptions}
              onChange={(e) => setMaxRedemptions(e.target.value)}
              placeholder="Unlimited if blank"
              className="mt-1 w-full rounded-xl border border-stone-200 bg-white px-3 py-2 text-sm text-stone-900 focus:border-amber-400 focus:outline-none focus:ring-2 focus:ring-amber-200"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-stone-700">Expiry Date</label>
            <input
              type="date"
              min={todayIso}
              value={expiresAt}
              onChange={(e) => setExpiresAt(e.target.value)}
              className="mt-1 w-full rounded-xl border border-stone-200 bg-white px-3 py-2 text-sm text-stone-900 focus:border-amber-400 focus:outline-none focus:ring-2 focus:ring-amber-200"
            />
          </div>

          <div className="sm:col-span-2">
            <label className="block text-xs font-semibold text-stone-700">
              Internal Note <span className="font-normal text-stone-400">(optional)</span>
            </label>
            <input
              type="text"
              value={note}
              onChange={(e) => setNote(e.target.value)}
              maxLength={300}
              placeholder="Campaign or partner reference note"
              className="mt-1 w-full rounded-xl border border-stone-200 bg-white px-3 py-2 text-sm text-stone-900 focus:border-amber-400 focus:outline-none focus:ring-2 focus:ring-amber-200"
            />
          </div>

          <div className="flex justify-end sm:col-span-2 lg:col-span-4">
            <button
              type="submit"
              disabled={creating}
              className="inline-flex items-center gap-1.5 rounded-xl bg-[#701414] px-5 py-2.5 text-sm font-semibold text-white transition hover:bg-[#480D0D] disabled:opacity-60"
            >
              <Plus className="h-4 w-4 text-[#F3D37A]" />
              {creating ? "Creating..." : "Create Coupon"}
            </button>
          </div>
        </form>
      </section>

      {/* Filter & Search Bar */}
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-amber-500/50 bg-white/75 px-4 py-3 shadow-sm backdrop-blur-md">
        <div className="flex flex-wrap items-center gap-1.5">
          {(["all", "active", "disabled", "expired"] as const).map((st) => (
            <button
              key={st}
              type="button"
              onClick={() => setStatusFilter(st)}
              className={`rounded-xl px-3 py-1.5 text-xs font-semibold capitalize transition ${
                statusFilter === st
                  ? "bg-[#701414] text-white"
                  : "border border-stone-200 bg-white text-stone-700 hover:bg-amber-50"
              }`}
            >
              {st}
            </button>
          ))}
        </div>

        <div className="relative w-full sm:w-72">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-amber-700/75" />
          <input
            type="search"
            value={searchCode}
            onChange={(e) => setSearchCode(e.target.value)}
            placeholder="Search by coupon code..."
            className="w-full rounded-xl border border-stone-200 bg-white py-2 pl-9 pr-3 text-sm text-stone-900 placeholder:text-stone-400 focus:border-amber-400 focus:outline-none focus:ring-2 focus:ring-amber-200"
          />
        </div>
      </div>

      {/* Coupons List */}
      {loading ? (
        <div className="flex justify-center py-12">
          <Loader2 className="h-6 w-6 animate-spin text-amber-700" />
        </div>
      ) : coupons.length === 0 ? (
        <div className="rounded-2xl border border-amber-500/50 bg-white/75 p-8 text-center text-sm text-stone-500">
          No coupons found for the selected filter.
        </div>
      ) : (
        <div className="grid gap-4 md:grid-cols-2">
          {coupons.map((coupon) => {
            const limit = coupon.max_redemptions;
            const pct = limit ? Math.min(100, Math.round((coupon.redemption_count / limit) * 100)) : 0;
            const benefitText =
              coupon.coupon_type === "free_access"
                ? `Free Access: ${coupon.free_access_days} day(s)`
                : coupon.coupon_type === "percent_discount"
                  ? `${coupon.discount_value}% Discount`
                  : `₹${coupon.discount_value} Flat Discount`;

            return (
              <div
                key={coupon.id}
                className="flex flex-col justify-between rounded-2xl border-[1.5px] border-amber-500/80 bg-white/80 p-4 shadow-sm backdrop-blur-md"
              >
                <div className="space-y-2.5">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <code className="rounded-lg border border-amber-300 bg-[#FAF3E3] px-2.5 py-1 text-sm font-bold tracking-wider text-[#480D0D]">
                        {coupon.code}
                      </code>
                      <button
                        type="button"
                        onClick={() => handleCopyCode(coupon)}
                        title="Copy coupon code"
                        className="inline-flex items-center gap-1 rounded-lg border border-stone-200 bg-white px-2 py-1 text-xs font-medium text-stone-700 hover:bg-amber-50"
                      >
                        {copiedId === coupon.id ? (
                          <>
                            <Check className="h-3.5 w-3.5 text-emerald-600" />
                            Copied
                          </>
                        ) : (
                          <>
                            <Copy className="h-3.5 w-3.5" />
                            Copy
                          </>
                        )}
                      </button>
                    </div>
                    <CouponStatusBadge status={coupon.status} />
                  </div>

                  <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-stone-700">
                    <span className="font-semibold text-[#701414]">{benefitText}</span>
                    <span>
                      Plan:{" "}
                      <span className="font-medium">
                        {coupon.target_plan === "any"
                          ? "Any Plan"
                          : coupon.target_plan === "personal"
                            ? "Basic"
                            : "Premium"}
                      </span>
                    </span>
                    <span>
                      Expires: <span className="font-medium">{coupon.expires_at}</span>
                    </span>
                  </div>

                  {coupon.note && <p className="text-xs text-stone-500">Note: {coupon.note}</p>}

                  <div>
                    <div className="flex items-center justify-between text-xs text-stone-600">
                      <span>Redemptions</span>
                      <span className="font-semibold text-stone-800">
                        {coupon.redemption_count}
                        {limit ? ` / ${limit}` : " (Unlimited)"}
                      </span>
                    </div>
                    {limit !== null && (
                      <div className="mt-1 h-2 w-full overflow-hidden rounded-full bg-stone-100">
                        <div
                          className="h-full rounded-full bg-[#701414] transition-all"
                          style={{ width: `${pct}%` }}
                        />
                      </div>
                    )}
                  </div>
                </div>

                <div className="mt-3 flex justify-end border-t border-stone-100 pt-2.5">
                  <button
                    type="button"
                    onClick={() => setToggleTarget(coupon)}
                    className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
                      coupon.is_active
                        ? "border border-red-200 bg-white text-red-700 hover:bg-red-50"
                        : "bg-emerald-700 text-white hover:bg-emerald-800"
                    }`}
                  >
                    <Power className="h-3.5 w-3.5" />
                    {coupon.is_active ? "Disable Coupon" : "Enable Coupon"}
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* Enable / Disable Coupon Confirmation Dialog */}
      {toggleTarget && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4 backdrop-blur-sm">
          <div
            role="dialog"
            aria-modal="true"
            className="w-full max-w-sm rounded-2xl border border-amber-300 bg-white p-6 shadow-xl"
          >
            <h3 className="text-base font-bold text-[#480D0D]">
              {toggleTarget.is_active ? "Disable Coupon?" : "Enable Coupon?"}
            </h3>
            <p className="mt-2 text-sm text-stone-600">
              Confirm you want to {toggleTarget.is_active ? "disable" : "enable"} coupon{" "}
              <code className="rounded bg-amber-50 px-1.5 py-0.5 font-bold text-[#480D0D]">
                {toggleTarget.code}
              </code>
              .
            </p>
            <div className="mt-5 flex justify-end gap-2">
              <button
                type="button"
                disabled={toggling}
                onClick={() => setToggleTarget(null)}
                className="rounded-xl border border-stone-200 bg-white px-4 py-2 text-xs font-semibold text-stone-700 hover:bg-stone-50"
              >
                Cancel
              </button>
              <button
                type="button"
                disabled={toggling}
                onClick={handleToggleConfirm}
                className={`rounded-xl px-4 py-2 text-xs font-semibold text-white disabled:opacity-60 ${
                  toggleTarget.is_active ? "bg-red-600 hover:bg-red-700" : "bg-emerald-700 hover:bg-emerald-800"
                }`}
              >
                {toggling
                  ? "Updating..."
                  : toggleTarget.is_active
                    ? "Yes, Disable"
                    : "Yes, Enable"}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

export default function AdminCouponsPage() {
  return <AdminShell>{() => <AdminCouponsContent />}</AdminShell>;
}

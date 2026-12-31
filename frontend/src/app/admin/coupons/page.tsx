"use client";

import { useCallback, useEffect, useState } from "react";
import {
  Check,
  CheckCircle2,
  Copy,
  Loader2,
  Plus,
  Power,
  RotateCcw,
  Search,
  Share2,
  Shuffle,
  Ticket,
  Trash2,
  Users,
} from "lucide-react";
import { AdminShell } from "@/components/AdminShell";
import { api, ApiError } from "@/lib/api";
import type { CouponItem, CouponStatus, CouponTargetPlan, CouponType, PlanItem } from "@/types";

const COUPON_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789";

function generateRandomCouponCode(length = 8): string {
  const bytes = new Uint8Array(length);
  if (typeof crypto !== "undefined" && typeof crypto.getRandomValues === "function") {
    crypto.getRandomValues(bytes);
  } else {
    for (let i = 0; i < length; i += 1) bytes[i] = Math.floor(Math.random() * 256);
  }
  let code = "";
  for (let i = 0; i < length; i += 1) {
    code += COUPON_ALPHABET[bytes[i] % COUPON_ALPHABET.length];
  }
  return code;
}

function calcDiscountedPrice(original: number, type: CouponType, value: number): number {
  if (!Number.isFinite(original) || original <= 0) return 0;
  if (type === "free_access") return 0;
  if (!Number.isFinite(value) || value <= 0) return original;
  if (type === "percent_discount") {
    const pct = Math.min(100, Math.max(0, value));
    return Math.max(0, Math.round(original * (1 - pct / 100) * 100) / 100);
  }
  return Math.max(0, Math.round((original - value) * 100) / 100);
}

function formatInr(amount: number): string {
  return `₹${Number.isInteger(amount) ? amount.toLocaleString("en-IN") : amount.toFixed(2)}`;
}

function getTodayIso(): string {
  const now = new Date();
  const y = now.getFullYear();
  const m = String(now.getMonth() + 1).padStart(2, "0");
  const d = String(now.getDate()).padStart(2, "0");
  return `${y}-${m}-${d}`;
}

function getDefaultExpiryIso(daysAhead = 30): string {
  const dt = new Date();
  dt.setDate(dt.getDate() + daysAhead);
  const y = dt.getFullYear();
  const m = String(dt.getMonth() + 1).padStart(2, "0");
  const d = String(dt.getDate()).padStart(2, "0");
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
  if (status === "used") {
    return (
      <span className="inline-flex items-center rounded-full border border-indigo-200 bg-indigo-50 px-2.5 py-0.5 text-[11px] font-semibold text-indigo-800">
        Used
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
  const [plans, setPlans] = useState<PlanItem[]>([]);
  const [statusFilter, setStatusFilter] = useState<"all" | CouponStatus>("all");
  const [searchCode, setSearchCode] = useState("");
  const [loading, setLoading] = useState(true);
  const [copiedId, setCopiedId] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  // Create form state
  const [couponType, setCouponType] = useState<CouponType>("percent_discount");
  const [targetPlan, setTargetPlan] = useState<CouponTargetPlan>("personal");
  const [freeDays, setFreeDays] = useState("");
  const [discountValue, setDiscountValue] = useState("");
  const [codeInput, setCodeInput] = useState("");
  const [maxRedemptions, setMaxRedemptions] = useState("");
  const [expiresAt, setExpiresAt] = useState(() => getDefaultExpiryIso(30));
  const [note, setNote] = useState("");
  const [creating, setCreating] = useState(false);

  const clearCreateForm = () => {
    setCouponType("percent_discount");
    setTargetPlan("personal");
    setFreeDays("");
    setDiscountValue("");
    setCodeInput("");
    setMaxRedemptions("");
    setExpiresAt(getDefaultExpiryIso(30));
    setNote("");
  };

  // Enable / disable confirmation modal
  const [toggleTarget, setToggleTarget] = useState<CouponItem | null>(null);
  const [toggling, setToggling] = useState(false);

  // Delete confirmation modal
  const [deleteTarget, setDeleteTarget] = useState<CouponItem | null>(null);
  const [deleting, setDeleting] = useState(false);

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
    if (!message) return;
    const timer = setTimeout(() => setMessage(null), 5000);
    return () => clearTimeout(timer);
  }, [message]);

  useEffect(() => {
    loadCoupons();
  }, [loadCoupons]);

  useEffect(() => {
    api
      .listAdminPlans()
      .then((list) => setPlans(list))
      .catch(() => {});
  }, []);

  const paidPlans = plans.filter((p) => p.slug === "personal" || p.slug === "business");
  const previewPlans = paidPlans.filter(
    (p) => targetPlan === "any" || p.slug === targetPlan
  );
  const previewDiscountNum = Number(discountValue);
  const canGenerateRandomCode =
    Boolean(expiresAt && expiresAt >= todayIso) &&
    (couponType === "free_access"
      ? /^\d+$/.test(freeDays.trim()) &&
        Number(freeDays.trim()) >= 1 &&
        Number(freeDays.trim()) <= 3650
      : couponType === "percent_discount"
        ? discountValue.trim() !== "" &&
          Number.isFinite(previewDiscountNum) &&
          previewDiscountNum >= 1 &&
          previewDiscountNum <= 100
        : discountValue.trim() !== "" &&
          Number.isFinite(previewDiscountNum) &&
          previewDiscountNum > 0);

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
      clearCreateForm();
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

  const handleShareCoupon = async (coupon: CouponItem) => {
    const planLabel =
      coupon.target_plan === "any"
        ? "any plan"
        : coupon.target_plan === "personal"
          ? "Basic Plan"
          : "Premium Plan";
    const benefit =
      coupon.coupon_type === "free_access"
        ? `${coupon.free_access_days} day(s) Free Access`
        : coupon.coupon_type === "percent_discount"
          ? `${coupon.discount_value}% discount`
          : `₹${coupon.discount_value} flat discount`;
    const shareText = `Use coupon code ${coupon.code} on Vedic Marg to get ${benefit} on ${planLabel}. Valid until ${coupon.expires_at}.`;

    try {
      if (typeof navigator !== "undefined" && typeof navigator.share === "function") {
        await navigator.share({
          title: `Vedic Marg Coupon: ${coupon.code}`,
          text: shareText,
        });
        return;
      }
    } catch (err) {
      if (err instanceof Error && err.name === "AbortError") return;
    }

    try {
      await navigator.clipboard.writeText(shareText);
      setMessage(`Share message for '${coupon.code}' copied to clipboard.`);
    } catch {
      setError(`Could not share '${coupon.code}' automatically.`);
    }
  };

  const handleDeleteConfirm = async () => {
    if (!deleteTarget) return;
    setDeleting(true);
    setMessage(null);
    setError(null);
    try {
      await api.deleteAdminCoupon(deleteTarget.id);
      setCoupons((prev) => prev.filter((c) => c.id !== deleteTarget.id));
      setMessage(`Coupon '${deleteTarget.code}' deleted permanently.`);
      setDeleteTarget(null);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to delete coupon.");
      setDeleteTarget(null);
    } finally {
      setDeleting(false);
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
                min={couponType === "percent_discount" ? 1 : 0.01}
                max={couponType === "percent_discount" ? 100 : undefined}
                step={couponType === "percent_discount" ? "1" : "0.01"}
                value={discountValue}
                onChange={(e) => setDiscountValue(e.target.value)}
                placeholder={couponType === "percent_discount" ? "e.g. 20 (min 1%)" : "e.g. 150 (min ₹1)"}
                className="mt-1 w-full rounded-xl border border-stone-200 bg-white px-3 py-2 text-sm text-stone-900 focus:border-amber-400 focus:outline-none focus:ring-2 focus:ring-amber-200"
              />
            </div>
          )}

          <div>
            <label className="block text-xs font-semibold text-stone-700">
              Coupon Code
            </label>
            <div className="mt-1 flex gap-1.5">
              <input
                type="text"
                value={codeInput}
                onChange={(e) => setCodeInput(e.target.value.toUpperCase())}
                maxLength={20}
                placeholder="Click Random or type"
                className="w-full rounded-xl border border-stone-200 bg-white px-3 py-2 text-sm font-mono uppercase text-stone-900 placeholder:font-sans placeholder:normal-case focus:border-amber-400 focus:outline-none focus:ring-2 focus:ring-amber-200"
              />
              <button
                type="button"
                disabled={!canGenerateRandomCode}
                onClick={() => {
                  if (!canGenerateRandomCode) return;
                  setCodeInput(generateRandomCouponCode(8));
                }}
                title={
                  canGenerateRandomCode
                    ? "Generate random coupon code"
                    : "Enter discount or duration first"
                }
                className="inline-flex shrink-0 items-center gap-1 rounded-xl border border-amber-400/70 bg-amber-50 px-3 py-2 text-xs font-semibold text-[#480D0D] transition hover:bg-amber-100 disabled:cursor-not-allowed disabled:opacity-50"
              >
                <Shuffle className="h-3.5 w-3.5" />
                Random
              </button>
            </div>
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

          {/* Live Discounted Cost Preview */}
          {previewPlans.length > 0 && (
            <div className="rounded-xl border border-amber-300/80 bg-[#FFFBF0] p-3.5 sm:col-span-2 lg:col-span-4">
              <div className="mb-2 text-xs font-bold uppercase tracking-wider text-[#5F1218]">
                Price After Discount Preview
              </div>
              <div className="grid gap-3 sm:grid-cols-2">
                {previewPlans.map((p) => {
                  const monthlyFinal = calcDiscountedPrice(p.monthly_price, couponType, previewDiscountNum);
                  const yearlyFinal = calcDiscountedPrice(p.yearly_price, couponType, previewDiscountNum);
                  const monthlySave = Math.max(0, Math.round((p.monthly_price - monthlyFinal) * 100) / 100);
                  const yearlySave = Math.max(0, Math.round((p.yearly_price - yearlyFinal) * 100) / 100);
                  return (
                    <div
                      key={p.id}
                      className="rounded-lg border border-amber-200 bg-white px-3.5 py-2.5 text-xs"
                    >
                      <div className="font-bold text-[#480D0D]">{p.name}</div>
                      <div className="mt-1.5 flex items-center justify-between gap-2 text-stone-700">
                        <span>Monthly:</span>
                        <span>
                          <span className="mr-1.5 text-stone-400 line-through">
                            {formatInr(p.monthly_price)}
                          </span>
                          <strong className="text-emerald-800">{formatInr(monthlyFinal)}</strong>
                          {monthlySave > 0 && (
                            <span className="ml-1.5 text-[11px] font-medium text-emerald-700">
                              (Save {formatInr(monthlySave)})
                            </span>
                          )}
                        </span>
                      </div>
                      <div className="mt-1 flex items-center justify-between gap-2 text-stone-700">
                        <span>Yearly:</span>
                        <span>
                          <span className="mr-1.5 text-stone-400 line-through">
                            {formatInr(p.yearly_price)}
                          </span>
                          <strong className="text-emerald-800">{formatInr(yearlyFinal)}</strong>
                          {yearlySave > 0 && (
                            <span className="ml-1.5 text-[11px] font-medium text-emerald-700">
                              (Save {formatInr(yearlySave)})
                            </span>
                          )}
                        </span>
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>
          )}

          <div className="flex flex-wrap items-center justify-end gap-2 sm:col-span-2 lg:col-span-4">
            <button
              type="button"
              onClick={() => {
                clearCreateForm();
                setError(null);
              }}
              disabled={creating}
              className="inline-flex items-center gap-1.5 rounded-xl border border-stone-300 bg-white px-4 py-2.5 text-sm font-semibold text-stone-700 transition hover:bg-stone-50 disabled:opacity-60"
            >
              <RotateCcw className="h-4 w-4 text-stone-500" />
              Clear
            </button>
            <button
              type="submit"
              disabled={creating || !canGenerateRandomCode}
              title={
                canGenerateRandomCode
                  ? "Create coupon"
                  : "Enter a discount greater than 0 (or valid duration) and future expiry date"
              }
              className="inline-flex items-center gap-1.5 rounded-xl bg-[#701414] px-5 py-2.5 text-sm font-semibold text-white transition hover:bg-[#480D0D] disabled:cursor-not-allowed disabled:opacity-50"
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
          {(["all", "active", "used", "disabled", "expired"] as const).map((st) => (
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
                      <button
                        type="button"
                        onClick={() => handleShareCoupon(coupon)}
                        title="Share coupon message"
                        className="inline-flex items-center gap-1 rounded-lg border border-amber-300 bg-amber-50 px-2 py-1 text-xs font-medium text-[#480D0D] hover:bg-amber-100"
                      >
                        <Share2 className="h-3.5 w-3.5" />
                        Share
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

                  {/* Used By details */}
                  {coupon.redemptions && coupon.redemptions.length > 0 && (
                    <div className="rounded-xl border border-indigo-200/80 bg-indigo-50/50 p-2.5 text-xs">
                      <div className="mb-1.5 flex items-center gap-1.5 font-semibold text-indigo-900">
                        <Users className="h-3.5 w-3.5" />
                        Used By ({coupon.redemptions.length})
                      </div>
                      <ul className="space-y-1">
                        {coupon.redemptions.map((r, rIdx) => (
                          <li
                            key={`${r.user_id || r.user_email}-${rIdx}`}
                            className="flex flex-wrap items-center justify-between gap-2 rounded-lg bg-white px-2.5 py-1.5 text-[11px] text-stone-700"
                          >
                            <div>
                              <span className="font-semibold text-stone-900">
                                {r.user_name || "User"}
                              </span>
                              {r.user_email && (
                                <span className="ml-1.5 text-stone-500">({r.user_email})</span>
                              )}
                            </div>
                            <div className="flex items-center gap-2 text-stone-600">
                              {r.plan_slug && (
                                <span className="font-medium capitalize">
                                  {r.plan_slug === "personal"
                                    ? "Basic"
                                    : r.plan_slug === "business"
                                      ? "Premium"
                                      : r.plan_slug}
                                </span>
                              )}
                              <span className="font-semibold text-emerald-800">
                                {formatInr(r.final_amount)}
                              </span>
                              {r.redeemed_at && (
                                <span>{new Date(r.redeemed_at).toLocaleDateString()}</span>
                              )}
                            </div>
                          </li>
                        ))}
                      </ul>
                    </div>
                  )}
                </div>

                <div className="mt-3 flex justify-end gap-2 border-t border-stone-100 pt-2.5">
                  <button
                    type="button"
                    onClick={() => setDeleteTarget(coupon)}
                    className="inline-flex items-center gap-1.5 rounded-lg border border-red-200 bg-white px-3 py-1.5 text-xs font-semibold text-red-700 transition hover:bg-red-50"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                    Delete
                  </button>
                  <button
                    type="button"
                    onClick={() => setToggleTarget(coupon)}
                    className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
                      coupon.is_active
                        ? "border border-amber-300 bg-white text-[#480D0D] hover:bg-amber-50"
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

      {/* Delete Coupon Confirmation Dialog */}
      {deleteTarget && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4 backdrop-blur-sm">
          <div
            role="dialog"
            aria-modal="true"
            className="w-full max-w-sm rounded-2xl border border-red-200 bg-white p-6 shadow-xl"
          >
            <h3 className="text-base font-bold text-[#480D0D]">Delete Coupon?</h3>
            <p className="mt-2 text-sm text-stone-600">
              Permanently delete coupon{" "}
              <code className="rounded bg-amber-50 px-1.5 py-0.5 font-bold text-[#480D0D]">
                {deleteTarget.code}
              </code>
              ? This action cannot be undone.
            </p>
            <div className="mt-5 flex justify-end gap-2">
              <button
                type="button"
                disabled={deleting}
                onClick={() => setDeleteTarget(null)}
                className="rounded-xl border border-stone-200 bg-white px-4 py-2 text-xs font-semibold text-stone-700 hover:bg-stone-50"
              >
                Cancel
              </button>
              <button
                type="button"
                disabled={deleting}
                onClick={handleDeleteConfirm}
                className="rounded-xl bg-red-600 px-4 py-2 text-xs font-semibold text-white hover:bg-red-700 disabled:opacity-60"
              >
                {deleting ? "Deleting..." : "Yes, Delete"}
              </button>
            </div>
          </div>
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

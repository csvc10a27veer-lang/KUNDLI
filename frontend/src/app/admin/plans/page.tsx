"use client";

import { useCallback, useEffect, useState } from "react";
import { CheckCircle2, CreditCard, Infinity as InfinityIcon, Loader2, Save } from "lucide-react";
import { AdminShell } from "@/components/AdminShell";
import { api, ApiError } from "@/lib/api";
import type { PlanItem } from "@/types";

interface EditablePlanState {
  name: string;
  monthly_price: string;
  yearly_price: string;
  free_kundli_limit: string;
  per_kundli_price: string;
  kundlis_per_day: string;
  kundlis_per_month: string;
  kundlis_per_year: string;
  is_unlimited: boolean;
}

function toDraft(p: PlanItem): EditablePlanState {
  return {
    name: p.name,
    monthly_price: String(p.monthly_price),
    yearly_price: String(p.yearly_price),
    free_kundli_limit: String(p.free_kundli_limit ?? 3),
    per_kundli_price: String(p.per_kundli_price ?? 0),
    kundlis_per_day: String(
      p.kundlis_per_day ?? (p.slug === "personal" ? 5 : p.slug === "business" ? 25 : 0)
    ),
    kundlis_per_month: String(
      p.kundlis_per_month ?? (p.slug === "personal" ? 50 : p.slug === "business" ? 250 : 0)
    ),
    kundlis_per_year: String(
      p.kundlis_per_year ?? (p.slug === "personal" ? 500 : p.slug === "business" ? 2500 : 0)
    ),
    is_unlimited: Boolean(p.is_unlimited),
  };
}

function AdminPlansContent() {
  const [plans, setPlans] = useState<PlanItem[]>([]);
  const [drafts, setDrafts] = useState<Record<string, EditablePlanState>>({});
  const [loading, setLoading] = useState(true);
  const [savingId, setSavingId] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadPlans = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const list = await api.listAdminPlans();
      setPlans(list);
      const nextDrafts: Record<string, EditablePlanState> = {};
      for (const p of list) {
        nextDrafts[p.id] = toDraft(p);
      }
      setDrafts(nextDrafts);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to load plans.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadPlans();
  }, [loadPlans]);

  const handlePlanSave = async (plan: PlanItem) => {
    const draft = drafts[plan.id];
    if (!draft) return;
    setMessage(null);
    setError(null);

    const name = draft.name.trim();
    if (name.length < 2) {
      setError(`Plan name for ${plan.slug} must be at least 2 characters.`);
      return;
    }

    let monthly = Number(draft.monthly_price);
    let yearly = Number(draft.yearly_price);
    let freeKundliLimit = plan.free_kundli_limit ?? 0;
    let perKundliPrice = plan.per_kundli_price ?? 0;
    let kundlisPerDay = plan.kundlis_per_day ?? 0;
    let kundlisPerMonth = plan.kundlis_per_month ?? 0;
    let kundlisPerYear = plan.kundlis_per_year ?? 0;

    if (plan.slug === "free") {
      if (!/^\d+$/.test(draft.free_kundli_limit.trim())) {
        setError("Number of free Kundlis must be a whole number (0 or greater).");
        return;
      }
      freeKundliLimit = Number(draft.free_kundli_limit.trim());
      perKundliPrice = Number(draft.per_kundli_price);
      if (!Number.isFinite(perKundliPrice) || perKundliPrice < 0) {
        setError("Amount per Kundli must be zero or a positive number.");
        return;
      }
      monthly = 0;
      yearly = 0;
    } else if (!Number.isFinite(monthly) || monthly < 0 || !Number.isFinite(yearly) || yearly < 0) {
      setError("Monthly and yearly prices must be zero or positive numbers.");
      return;
    }

    if ((plan.slug === "personal" || plan.slug === "business") && !draft.is_unlimited) {
      if (
        !/^\d+$/.test(draft.kundlis_per_day.trim()) ||
        !/^\d+$/.test(draft.kundlis_per_month.trim()) ||
        !/^\d+$/.test(draft.kundlis_per_year.trim())
      ) {
        setError("Kundli limits per day, month, and year must be whole numbers (0 or greater).");
        return;
      }
      kundlisPerDay = Number(draft.kundlis_per_day.trim());
      kundlisPerMonth = Number(draft.kundlis_per_month.trim());
      kundlisPerYear = Number(draft.kundlis_per_year.trim());
    }

    setSavingId(plan.id);
    try {
      const updated = await api.updateAdminPlan(plan.id, {
        name,
        monthly_price: monthly,
        yearly_price: yearly,
        free_kundli_limit: freeKundliLimit,
        per_kundli_price: perKundliPrice,
        kundlis_per_day: kundlisPerDay,
        kundlis_per_month: kundlisPerMonth,
        kundlis_per_year: kundlisPerYear,
        is_unlimited: plan.slug === "business" ? draft.is_unlimited : false,
      });
      setPlans((prev) => prev.map((item) => (item.id === updated.id ? updated : item)));
      setDrafts((prev) => ({
        ...prev,
        [updated.id]: toDraft(updated),
      }));
      setMessage(`Updated '${updated.name}' settings successfully.`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to update plan.");
    } finally {
      setSavingId(null);
    }
  };

  return (
    <div className="space-y-4">
      <div className="rounded-2xl border-[1.5px] border-amber-500/80 bg-white/75 p-4 shadow-sm backdrop-blur-md">
        <h2 className="text-base font-bold text-[#480D0D]">Plan Management</h2>
        <p className="text-xs text-stone-600">
          Configure free Kundli allowance &amp; per-Kundli pricing for Free users, and monthly/yearly pricing for paid tiers.
        </p>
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

      {loading ? (
        <div className="flex justify-center py-12">
          <Loader2 className="h-6 w-6 animate-spin text-amber-700" />
        </div>
      ) : (
        <div className="grid gap-4 md:grid-cols-3">
          {plans.map((plan) => {
            const draft = drafts[plan.id] || toDraft(plan);
            const isSaving = savingId === plan.id;

            return (
              <div
                key={plan.id}
                className="flex flex-col justify-between rounded-2xl border-[1.5px] border-amber-500/80 bg-white/80 p-5 shadow-sm backdrop-blur-md"
              >
                <div className="space-y-4">
                  <div className="flex items-center justify-between">
                    <span className="inline-flex items-center gap-1.5 rounded-full border border-amber-400/60 bg-amber-50 px-2.5 py-0.5 text-xs font-bold uppercase tracking-wider text-[#701414]">
                      <CreditCard className="h-3.5 w-3.5" />
                      {plan.slug === "personal" ? "basic" : plan.slug === "business" ? "premium" : plan.slug}
                    </span>
                    {plan.updated_at && (
                      <span className="text-[11px] text-stone-500">
                        Updated {new Date(plan.updated_at).toLocaleDateString()}
                      </span>
                    )}
                  </div>

                  <div>
                    <label className="block text-xs font-semibold text-stone-700">Plan Name</label>
                    <input
                      type="text"
                      value={draft.name}
                      onChange={(e) =>
                        setDrafts((prev) => ({
                          ...prev,
                          [plan.id]: { ...draft, name: e.target.value },
                        }))
                      }
                      className="mt-1 w-full rounded-xl border border-stone-200 bg-white px-3 py-2 text-sm text-stone-900 focus:border-amber-400 focus:outline-none focus:ring-2 focus:ring-amber-200"
                    />
                  </div>

                  {plan.slug === "free" ? (
                    <div className="grid grid-cols-2 gap-3">
                      <div>
                        <label className="block text-xs font-semibold text-stone-700">No. of Free Kundlis</label>
                        <input
                          type="number"
                          min="0"
                          step="1"
                          value={draft.free_kundli_limit}
                          onChange={(e) =>
                            setDrafts((prev) => ({
                              ...prev,
                              [plan.id]: { ...draft, free_kundli_limit: e.target.value },
                            }))
                          }
                          className="mt-1 w-full rounded-xl border border-stone-200 bg-white px-3 py-2 text-sm text-stone-900 focus:border-amber-400 focus:outline-none focus:ring-2 focus:ring-amber-200"
                        />
                      </div>
                      <div>
                        <label className="block text-xs font-semibold text-stone-700">Amount / Kundli (₹)</label>
                        <input
                          type="number"
                          min="0"
                          step="0.01"
                          value={draft.per_kundli_price}
                          onChange={(e) =>
                            setDrafts((prev) => ({
                              ...prev,
                              [plan.id]: { ...draft, per_kundli_price: e.target.value },
                            }))
                          }
                          className="mt-1 w-full rounded-xl border border-stone-200 bg-white px-3 py-2 text-sm text-stone-900 focus:border-amber-400 focus:outline-none focus:ring-2 focus:ring-amber-200"
                        />
                      </div>
                    </div>
                  ) : (
                    <div className="space-y-3">
                      <div className="grid grid-cols-2 gap-3">
                        <div>
                          <label className="block text-xs font-semibold text-stone-700">Monthly Price (₹)</label>
                          <input
                            type="number"
                            min="0"
                            step="0.01"
                            value={draft.monthly_price}
                            onChange={(e) =>
                              setDrafts((prev) => ({
                                ...prev,
                                [plan.id]: { ...draft, monthly_price: e.target.value },
                              }))
                            }
                            className="mt-1 w-full rounded-xl border border-stone-200 bg-white px-3 py-2 text-sm text-stone-900 focus:border-amber-400 focus:outline-none focus:ring-2 focus:ring-amber-200"
                          />
                        </div>
                        <div>
                          <label className="block text-xs font-semibold text-stone-700">Yearly Price (₹)</label>
                          <input
                            type="number"
                            min="0"
                            step="0.01"
                            value={draft.yearly_price}
                            onChange={(e) =>
                              setDrafts((prev) => ({
                                ...prev,
                                [plan.id]: { ...draft, yearly_price: e.target.value },
                              }))
                            }
                            className="mt-1 w-full rounded-xl border border-stone-200 bg-white px-3 py-2 text-sm text-stone-900 focus:border-amber-400 focus:outline-none focus:ring-2 focus:ring-amber-200"
                          />
                        </div>
                      </div>

                      {(plan.slug === "personal" || plan.slug === "business") && (
                        <div className="space-y-2.5 pt-1">
                          {plan.slug === "business" && (
                            <button
                              type="button"
                              onClick={() =>
                                setDrafts((prev) => ({
                                  ...prev,
                                  [plan.id]: { ...draft, is_unlimited: !draft.is_unlimited },
                                }))
                              }
                              aria-pressed={draft.is_unlimited}
                              className={`inline-flex w-full items-center justify-center gap-2 rounded-xl border px-3 py-2 text-xs font-semibold transition ${
                                draft.is_unlimited
                                  ? "border-amber-600 bg-gradient-to-r from-[#5F1218] to-[#7C2D12] text-[#F3D37A] shadow-sm"
                                  : "border-amber-300 bg-amber-50/70 text-[#480D0D] hover:bg-amber-100"
                              }`}
                            >
                              <InfinityIcon className="h-4 w-4" />
                              {draft.is_unlimited ? "Unlimited Enabled" : "Set Unlimited Kundlis"}
                            </button>
                          )}

                          {plan.slug === "business" && draft.is_unlimited ? (
                            <div className="rounded-xl border border-amber-300/80 bg-[#FFFBF0] px-3 py-2.5 text-center text-xs font-semibold text-[#5F1218]">
                              Unlimited Kundlis (no daily, monthly, or yearly cap)
                            </div>
                          ) : (
                            <div className="grid grid-cols-3 gap-2.5">
                              <div>
                                <label className="block text-[11px] font-semibold text-stone-700">Kundlis / Day</label>
                                <input
                                  type="number"
                                  min="0"
                                  step="1"
                                  value={draft.kundlis_per_day}
                                  onChange={(e) =>
                                    setDrafts((prev) => ({
                                      ...prev,
                                      [plan.id]: { ...draft, kundlis_per_day: e.target.value },
                                    }))
                                  }
                                  className="mt-1 w-full rounded-xl border border-stone-200 bg-white px-2.5 py-2 text-sm text-stone-900 focus:border-amber-400 focus:outline-none focus:ring-2 focus:ring-amber-200"
                                />
                              </div>
                              <div>
                                <label className="block text-[11px] font-semibold text-stone-700">Kundlis / Month</label>
                                <input
                                  type="number"
                                  min="0"
                                  step="1"
                                  value={draft.kundlis_per_month}
                                  onChange={(e) =>
                                    setDrafts((prev) => ({
                                      ...prev,
                                      [plan.id]: { ...draft, kundlis_per_month: e.target.value },
                                    }))
                                  }
                                  className="mt-1 w-full rounded-xl border border-stone-200 bg-white px-2.5 py-2 text-sm text-stone-900 focus:border-amber-400 focus:outline-none focus:ring-2 focus:ring-amber-200"
                                />
                              </div>
                              <div>
                                <label className="block text-[11px] font-semibold text-stone-700">Kundlis / Year</label>
                                <input
                                  type="number"
                                  min="0"
                                  step="1"
                                  value={draft.kundlis_per_year}
                                  onChange={(e) =>
                                    setDrafts((prev) => ({
                                      ...prev,
                                      [plan.id]: { ...draft, kundlis_per_year: e.target.value },
                                    }))
                                  }
                                  className="mt-1 w-full rounded-xl border border-stone-200 bg-white px-2.5 py-2 text-sm text-stone-900 focus:border-amber-400 focus:outline-none focus:ring-2 focus:ring-amber-200"
                                />
                              </div>
                            </div>
                          )}
                        </div>
                      )}
                    </div>
                  )}
                </div>

                <button
                  type="button"
                  disabled={isSaving}
                  onClick={() => handlePlanSave(plan)}
                  className="mt-5 inline-flex w-full items-center justify-center gap-1.5 rounded-xl bg-[#701414] px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-[#480D0D] disabled:opacity-60"
                >
                  <Save className="h-4 w-4 text-[#F3D37A]" />
                  {isSaving ? "Saving..." : "Save Plan"}
                </button>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}

export default function AdminPlansPage() {
  return <AdminShell>{() => <AdminPlansContent />}</AdminShell>;
}

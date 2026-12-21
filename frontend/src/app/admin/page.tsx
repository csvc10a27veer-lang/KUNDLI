"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import {
  ArrowRight,
  Briefcase,
  Crown,
  RefreshCw,
  Star,
  UserCheck,
  UserPlus,
  Users,
} from "lucide-react";
import { AdminShell } from "@/components/AdminShell";
import { api, ApiError } from "@/lib/api";
import type { AdminOverview } from "@/types";

function AdminOverviewContent() {
  const [data, setData] = useState<AdminOverview | null>(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadOverview = useCallback(async (isRefresh = false) => {
    if (isRefresh) setRefreshing(true);
    else setLoading(true);
    setError(null);
    try {
      const res = await api.getAdminOverview();
      setData(res);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Unable to load overview metrics.");
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  useEffect(() => {
    loadOverview(false);
  }, [loadOverview]);

  const total = data?.total_users ?? 0;
  const premiumPct = total > 0 ? Math.round(((data?.premium_users ?? 0) / total) * 100) : 0;
  const freePct = total > 0 ? 100 - premiumPct : 0;

  return (
    <div className="space-y-4">
      {/* Top refresh bar & last updated time */}
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-amber-500/45 bg-white/75 px-4 py-3 shadow-sm backdrop-blur-md">
        <div className="text-xs text-stone-600 sm:text-sm">
          <span className="font-semibold text-stone-800">Last updated:</span>{" "}
          {data?.last_updated_at
            ? new Date(data.last_updated_at).toLocaleString()
            : loading
              ? "Loading..."
              : "—"}
        </div>
        <button
          type="button"
          onClick={() => loadOverview(true)}
          disabled={refreshing || loading}
          className="inline-flex items-center gap-2 rounded-xl border border-amber-500/70 bg-amber-50 px-3.5 py-1.5 text-xs font-semibold text-[#480D0D] transition hover:bg-amber-100 disabled:opacity-60 sm:text-sm"
        >
          <RefreshCw className={`h-3.5 w-3.5 ${refreshing ? "animate-spin" : ""}`} />
          {refreshing ? "Refreshing..." : "Refresh Overview"}
        </button>
      </div>

      {error && (
        <div role="alert" className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800">
          {error}
        </div>
      )}

      {loading && !data ? (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {Array.from({ length: 6 }).map((_, i) => (
            <div key={i} className="h-28 animate-pulse rounded-2xl border border-amber-200 bg-white/60" />
          ))}
        </div>
      ) : (
        data && (
          <>
            {/* Key metrics */}
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
              <div className="rounded-2xl border-[1.5px] border-amber-500/75 bg-white/75 p-4 shadow-sm backdrop-blur-md">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-semibold uppercase tracking-wider text-stone-500">Total Users</span>
                  <Users className="h-5 w-5 text-[#701414]" />
                </div>
                <div className="mt-2 text-3xl font-bold text-[#480D0D]">{data.total_users}</div>
                <p className="mt-1 text-xs text-stone-500">All registered accounts in portal</p>
              </div>

              <div className="rounded-2xl border-[1.5px] border-amber-500/75 bg-white/75 p-4 shadow-sm backdrop-blur-md">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-semibold uppercase tracking-wider text-stone-500">Business Users</span>
                  <Briefcase className="h-5 w-5 text-amber-700" />
                </div>
                <div className="mt-2 text-3xl font-bold text-[#480D0D]">{data.business_users}</div>
                <p className="mt-1 text-xs text-stone-500">Accounts marked as Business</p>
              </div>

              <div className="rounded-2xl border-[1.5px] border-amber-500/75 bg-white/75 p-4 shadow-sm backdrop-blur-md">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-semibold uppercase tracking-wider text-stone-500">Premium Users</span>
                  <Crown className="h-5 w-5 text-[#701414]" />
                </div>
                <div className="mt-2 text-3xl font-bold text-[#701414]">{data.premium_users}</div>
                <p className="mt-1 text-xs text-stone-500">Active Basic &amp; Premium plans</p>
              </div>

              <div className="rounded-2xl border-[1.5px] border-amber-500/75 bg-white/75 p-4 shadow-sm backdrop-blur-md">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-semibold uppercase tracking-wider text-stone-500">Free Users</span>
                  <UserCheck className="h-5 w-5 text-stone-600" />
                </div>
                <div className="mt-2 text-3xl font-bold text-stone-800">{data.free_users}</div>
                <p className="mt-1 text-xs text-stone-500">
                  {data.expired_users > 0 ? `Includes ${data.expired_users} expired membership(s)` : "On Free plan"}
                </p>
              </div>

              <div className="rounded-2xl border-[1.5px] border-amber-500/75 bg-white/75 p-4 shadow-sm backdrop-blur-md">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-semibold uppercase tracking-wider text-stone-500">
                    Average User Rating
                  </span>
                  <Star className="h-5 w-5 fill-[#F3D37A] text-amber-600" />
                </div>
                <div className="mt-2 flex items-baseline gap-2">
                  <span className="text-3xl font-bold text-[#480D0D]">
                    {data.rating_count > 0 ? data.average_rating.toFixed(1) : "0.0"}
                  </span>
                  <span className="text-sm text-stone-500">/ 5.0</span>
                </div>
                <p className="mt-1 text-xs text-stone-500">
                  {data.rating_count} {data.rating_count === 1 ? "rating" : "ratings"} submitted
                </p>
              </div>

              <div className="rounded-2xl border-[1.5px] border-amber-500/75 bg-white/75 p-4 shadow-sm backdrop-blur-md">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-semibold uppercase tracking-wider text-stone-500">
                    New Users (Last 7 Days)
                  </span>
                  <UserPlus className="h-5 w-5 text-emerald-700" />
                </div>
                <div className="mt-2 text-3xl font-bold text-emerald-800">{data.new_users_last_7_days}</div>
                <p className="mt-1 text-xs text-stone-500">Joined within past 7 days</p>
              </div>
            </div>

            {/* Visual comparison of Premium vs Free membership */}
            <section className="rounded-2xl border-[1.5px] border-amber-500/85 bg-white/75 p-5 shadow-sm backdrop-blur-md">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <h2 className="text-base font-bold text-[#480D0D]">
                    Premium vs. Free Membership Comparison
                  </h2>
                  <p className="text-xs text-stone-600">
                    Visual breakdown across all {data.total_users} registered user(s)
                  </p>
                </div>
                <Link
                  href="/admin/users"
                  className="inline-flex items-center gap-1 text-xs font-semibold text-[#701414] hover:underline"
                >
                  Manage Memberships <ArrowRight className="h-3.5 w-3.5" />
                </Link>
              </div>

              <div className="mt-4 h-6 w-full overflow-hidden rounded-full border border-amber-300 bg-stone-100">
                {total > 0 ? (
                  <div className="flex h-full w-full">
                    <div
                      className="flex h-full items-center justify-center bg-[#701414] text-[11px] font-bold text-white transition-all duration-500"
                      style={{ width: `${premiumPct}%` }}
                      title={`Premium: ${data.premium_users} (${premiumPct}%)`}
                    >
                      {premiumPct >= 12 ? `${premiumPct}%` : ""}
                    </div>
                    <div
                      className="flex h-full items-center justify-center bg-[#F3D37A] text-[11px] font-bold text-[#3B0D11] transition-all duration-500"
                      style={{ width: `${freePct}%` }}
                      title={`Free: ${data.free_users} (${freePct}%)`}
                    >
                      {freePct >= 12 ? `${freePct}%` : ""}
                    </div>
                  </div>
                ) : (
                  <div className="flex h-full items-center justify-center text-xs text-stone-500">
                    No users yet
                  </div>
                )}
              </div>

              <div className="mt-4 grid gap-3 sm:grid-cols-2">
                <div className="flex items-center justify-between rounded-xl border border-[#701414]/25 bg-[#701414]/5 px-4 py-3">
                  <div className="flex items-center gap-2.5">
                    <span className="h-3.5 w-3.5 rounded-full bg-[#701414]" aria-hidden="true" />
                    <div>
                      <div className="text-sm font-semibold text-[#480D0D]">Premium Memberships</div>
                      <div className="text-xs text-stone-600">Active Basic &amp; Premium plans</div>
                    </div>
                  </div>
                  <div className="text-right">
                    <div className="text-lg font-bold text-[#701414]">{data.premium_users}</div>
                    <div className="text-xs font-medium text-stone-600">{premiumPct}%</div>
                  </div>
                </div>

                <div className="flex items-center justify-between rounded-xl border border-amber-400/50 bg-amber-50/70 px-4 py-3">
                  <div className="flex items-center gap-2.5">
                    <span className="h-3.5 w-3.5 rounded-full bg-[#F3D37A] ring-1 ring-amber-600/40" aria-hidden="true" />
                    <div>
                      <div className="text-sm font-semibold text-stone-900">Free Plan Users</div>
                      <div className="text-xs text-stone-600">Standard Free tier accounts</div>
                    </div>
                  </div>
                  <div className="text-right">
                    <div className="text-lg font-bold text-stone-900">{data.free_users}</div>
                    <div className="text-xs font-medium text-stone-600">{freePct}%</div>
                  </div>
                </div>
              </div>
            </section>
          </>
        )
      )}
    </div>
  );
}

export default function AdminDashboardPage() {
  return <AdminShell>{() => <AdminOverviewContent />}</AdminShell>;
}

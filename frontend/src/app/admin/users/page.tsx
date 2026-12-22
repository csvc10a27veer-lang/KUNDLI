"use client";

import { useCallback, useEffect, useState } from "react";
import {
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  Crown,
  Eye,
  Loader2,
  Pencil,
  Save,
  Search,
  ShieldOff,
  X,
} from "lucide-react";
import { AdminShell } from "@/components/AdminShell";
import { api, ApiError } from "@/lib/api";
import type {
  AdminUserItem,
  BrandingScope,
  LogoShape,
  MembershipDurationType,
  OrganizationSettings,
} from "@/types";

function AccountTypeBadge({ type }: { type: AdminUserItem["account_type"] }) {
  if (type === "business") {
    return (
      <span className="inline-flex items-center rounded-full border border-indigo-200 bg-indigo-50 px-2.5 py-0.5 text-[11px] font-semibold text-indigo-800">
        Business
      </span>
    );
  }
  return (
    <span className="inline-flex items-center rounded-full border border-stone-200 bg-stone-100 px-2.5 py-0.5 text-[11px] font-semibold text-stone-700">
      Personal
    </span>
  );
}

function planDisplayName(plan: string): string {
  if (plan === "personal") return "Basic";
  if (plan === "business") return "Premium";
  return "Free";
}

function MembershipBadge({ status }: { status: AdminUserItem["membership_status"] }) {
  switch (status) {
    case "business":
      return (
        <span className="inline-flex items-center rounded-full border border-[#701414]/30 bg-[#701414] px-2.5 py-0.5 text-[11px] font-semibold text-white">
          Premium
        </span>
      );
    case "personal":
      return (
        <span className="inline-flex items-center rounded-full border border-amber-500/60 bg-[#F3D37A] px-2.5 py-0.5 text-[11px] font-semibold text-[#3B0D11]">
          Basic
        </span>
      );
    case "expired":
      return (
        <span className="inline-flex items-center rounded-full border border-red-200 bg-red-50 px-2.5 py-0.5 text-[11px] font-semibold text-red-700">
          Expired
        </span>
      );
    default:
      return (
        <span className="inline-flex items-center rounded-full border border-stone-200 bg-white px-2.5 py-0.5 text-[11px] font-semibold text-stone-600">
          Free
        </span>
      );
  }
}

function AdminUsersContent() {
  const [searchInput, setSearchInput] = useState("");
  const [debouncedQuery, setDebouncedQuery] = useState("");
  const [page, setPage] = useState(1);
  const limit = 10;

  const [users, setUsers] = useState<AdminUserItem[]>([]);
  const [total, setTotal] = useState(0);
  const [totalPages, setTotalPages] = useState(1);
  const [loading, setLoading] = useState(true);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  // Grant membership modal state
  const [grantTarget, setGrantTarget] = useState<AdminUserItem | null>(null);
  const [grantPlan, setGrantPlan] = useState<"personal" | "business">("personal");
  const [grantDuration, setGrantDuration] = useState<MembershipDurationType>("monthly");
  const [customDays, setCustomDays] = useState("30");
  const [grantError, setGrantError] = useState<string | null>(null);
  const [granting, setGranting] = useState(false);

  // Revoke confirmation modal state
  const [revokeTarget, setRevokeTarget] = useState<AdminUserItem | null>(null);
  const [revoking, setRevoking] = useState(false);

  // View / Edit user settings modal state
  const [settingsTarget, setSettingsTarget] = useState<AdminUserItem | null>(null);
  const [settingsData, setSettingsData] = useState<OrganizationSettings | null>(null);
  const [settingsLoading, setSettingsLoading] = useState(false);
  const [settingsEditing, setSettingsEditing] = useState(false);
  const [settingsSaving, setSettingsSaving] = useState(false);
  const [settingsError, setSettingsError] = useState<string | null>(null);
  const [settingsMessage, setSettingsMessage] = useState<string | null>(null);

  // Debounce search input by 350ms before triggering API call
  useEffect(() => {
    const timer = setTimeout(() => {
      setDebouncedQuery(searchInput.trim());
      setPage(1);
    }, 350);
    return () => clearTimeout(timer);
  }, [searchInput]);

  const loadUsers = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.listAdminUsers({ q: debouncedQuery, page, limit });
      setUsers(res.items);
      setTotal(res.total);
      setTotalPages(res.total_pages);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to load users.");
    } finally {
      setLoading(false);
    }
  }, [debouncedQuery, page]);

  useEffect(() => {
    loadUsers();
  }, [loadUsers]);

  const openGrantModal = (u: AdminUserItem) => {
    setGrantTarget(u);
    setGrantPlan(u.account_type === "business" ? "business" : "personal");
    setGrantDuration("monthly");
    setCustomDays("30");
    setGrantError(null);
  };

  const handleGrantSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!grantTarget) return;
    setGrantError(null);

    let parsedDays: number | undefined;
    if (grantDuration === "custom") {
      if (!/^\d+$/.test(customDays.trim())) {
        setGrantError("Custom duration must be a whole number from 1 to 3650.");
        return;
      }
      parsedDays = Number(customDays.trim());
      if (!Number.isInteger(parsedDays) || parsedDays < 1 || parsedDays > 3650) {
        setGrantError("Custom duration must be a whole number from 1 to 3650.");
        return;
      }
    }

    setGranting(true);
    setMessage(null);
    setError(null);
    try {
      const updated = await api.grantUserMembership(grantTarget.id, {
        plan: grantPlan,
        duration_type: grantDuration,
        custom_days: parsedDays,
      });
      setUsers((prev) => prev.map((item) => (item.id === updated.id ? updated : item)));
      setMessage(`Granted ${planDisplayName(grantPlan)} membership to ${updated.full_name}.`);
      setGrantTarget(null);
      await loadUsers();
    } catch (err) {
      setGrantError(err instanceof ApiError ? err.message : "Failed to grant membership.");
    } finally {
      setGranting(false);
    }
  };

  const openViewSettingsModal = async (u: AdminUserItem) => {
    setSettingsTarget(u);
    setSettingsData(null);
    setSettingsEditing(false);
    setSettingsError(null);
    setSettingsMessage(null);
    setSettingsLoading(true);
    try {
      const data = await api.getAdminUserSettings(u.id);
      setSettingsData(data);
    } catch (err) {
      setSettingsError(err instanceof ApiError ? err.message : "Failed to load user settings.");
    } finally {
      setSettingsLoading(false);
    }
  };

  const handleSaveUserSettings = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!settingsTarget || !settingsData) return;
    setSettingsSaving(true);
    setSettingsError(null);
    setSettingsMessage(null);
    try {
      const updated = await api.updateAdminUserSettings(settingsTarget.id, {
        organization_name: settingsData.organization_name,
        organization_name_hi: settingsData.organization_name_hi || "",
        tagline: settingsData.tagline,
        address: settingsData.address,
        phone: settingsData.phone,
        email: settingsData.email,
        website: settingsData.website,
        primary_color: settingsData.primary_color,
        secondary_color: settingsData.secondary_color,
        accent_color: settingsData.accent_color,
        logo_shape: settingsData.logo_shape || "circle",
        branding_scope: settingsData.branding_scope,
        ai_explanations_enabled: settingsData.ai_explanations_enabled,
        calculation_conventions: settingsData.calculation_conventions,
      });
      setSettingsData(updated);
      setSettingsEditing(false);
      setSettingsMessage(`Saved settings for ${settingsTarget.full_name}.`);
    } catch (err) {
      setSettingsError(err instanceof ApiError ? err.message : "Failed to save user settings.");
    } finally {
      setSettingsSaving(false);
    }
  };

  const handleRevokeConfirm = async () => {
    if (!revokeTarget) return;
    setRevoking(true);
    setMessage(null);
    setError(null);
    try {
      const updated = await api.revokeUserMembership(revokeTarget.id);
      setUsers((prev) => prev.map((item) => (item.id === updated.id ? updated : item)));
      setMessage(`Revoked membership for ${updated.full_name} and returned to Free plan.`);
      setRevokeTarget(null);
      await loadUsers();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to revoke membership.");
      setRevokeTarget(null);
    } finally {
      setRevoking(false);
    }
  };

  return (
    <div className="space-y-4">
      {/* Search & header */}
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border-[1.5px] border-amber-500/80 bg-white/75 p-4 shadow-sm backdrop-blur-md">
        <div>
          <h2 className="text-base font-bold text-[#480D0D]">User &amp; Membership Management</h2>
          <p className="text-xs text-stone-600">{total} user(s) found</p>
        </div>

        <div className="relative w-full sm:w-80">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-amber-700/75" />
          <input
            type="search"
            value={searchInput}
            onChange={(e) => setSearchInput(e.target.value)}
            placeholder="Search by user name or mobile..."
            className="w-full rounded-xl border border-stone-200 bg-white py-2 pl-9 pr-3 text-sm text-stone-900 placeholder:text-stone-400 focus:border-amber-400 focus:outline-none focus:ring-2 focus:ring-amber-200"
          />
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

      {/* Users table */}
      <div className="overflow-hidden rounded-2xl border-[1.5px] border-amber-500/80 bg-white/80 shadow-sm backdrop-blur-md">
        <div className="overflow-x-auto">
          <table className="w-full border-collapse text-left text-sm">
            <thead>
              <tr className="border-b border-amber-200/80 bg-[#FAF3E3] text-xs font-semibold uppercase tracking-wider text-[#480D0D]">
                <th className="px-4 py-3">User Name</th>
                <th className="px-4 py-3">Mobile</th>
                <th className="px-4 py-3">Account Type</th>
                <th className="px-4 py-3">Plan / Status</th>
                <th className="px-4 py-3">Membership Expiry</th>
                <th className="px-4 py-3">Join Date</th>
                <th className="px-4 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-stone-100">
              {loading && users.length === 0 ? (
                <tr>
                  <td colSpan={7} className="px-4 py-10 text-center text-stone-500">
                    <Loader2 className="mx-auto h-5 w-5 animate-spin text-amber-700" />
                  </td>
                </tr>
              ) : users.length === 0 ? (
                <tr>
                  <td colSpan={7} className="px-4 py-10 text-center text-sm text-stone-500">
                    No users matched your search.
                  </td>
                </tr>
              ) : (
                users.map((u) => (
                  <tr key={u.id} className="hover:bg-amber-50/40">
                    <td className="px-4 py-3">
                      <div className="font-semibold text-stone-900">{u.full_name}</div>
                      <div className="text-xs text-stone-500">{u.email}</div>
                    </td>
                    <td className="whitespace-nowrap px-4 py-3 text-stone-700">
                      {u.mobile || <span className="text-stone-400">—</span>}
                    </td>
                    <td className="px-4 py-3">
                      <AccountTypeBadge type={u.account_type} />
                    </td>
                    <td className="px-4 py-3">
                      <MembershipBadge status={u.membership_status} />
                    </td>
                    <td className="whitespace-nowrap px-4 py-3 text-xs text-stone-700">
                      {u.membership_expires_at ? new Date(u.membership_expires_at).toLocaleDateString() : "—"}
                    </td>
                    <td className="whitespace-nowrap px-4 py-3 text-xs text-stone-600">
                      {new Date(u.created_at).toLocaleDateString()}
                    </td>
                    <td className="whitespace-nowrap px-4 py-3 text-right">
                      <div className="inline-flex items-center gap-2">
                        <button
                          type="button"
                          onClick={() => openViewSettingsModal(u)}
                          className="inline-flex items-center gap-1 rounded-lg border border-amber-400/70 bg-amber-50 px-2.5 py-1.5 text-xs font-semibold text-[#480D0D] transition hover:bg-amber-100"
                        >
                          <Eye className="h-3.5 w-3.5" />
                          View
                        </button>
                        <button
                          type="button"
                          onClick={() => openGrantModal(u)}
                          className="inline-flex items-center gap-1 rounded-lg bg-[#701414] px-2.5 py-1.5 text-xs font-semibold text-white transition hover:bg-[#480D0D]"
                        >
                          <Crown className="h-3.5 w-3.5 text-[#F3D37A]" />
                          Grant
                        </button>
                        {u.plan !== "free" && (
                          <button
                            type="button"
                            onClick={() => setRevokeTarget(u)}
                            className="inline-flex items-center gap-1 rounded-lg border border-red-200 bg-white px-2.5 py-1.5 text-xs font-semibold text-red-700 transition hover:bg-red-50"
                          >
                            <ShieldOff className="h-3.5 w-3.5" />
                            Revoke
                          </button>
                        )}
                      </div>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>

        {/* Pagination */}
        <div className="flex flex-wrap items-center justify-between gap-2 border-t border-amber-200/70 bg-[#FFFDF8] px-4 py-3 text-xs text-stone-600">
          <span>
            Page <span className="font-semibold text-stone-900">{page}</span> of{" "}
            <span className="font-semibold text-stone-900">{totalPages}</span> ({total} total)
          </span>
          <div className="flex items-center gap-2">
            <button
              type="button"
              disabled={page <= 1 || loading}
              onClick={() => setPage((p) => Math.max(1, p - 1))}
              className="inline-flex items-center gap-1 rounded-lg border border-stone-200 bg-white px-2.5 py-1 font-medium text-stone-700 hover:bg-stone-50 disabled:opacity-50"
            >
              <ChevronLeft className="h-3.5 w-3.5" /> Prev
            </button>
            <button
              type="button"
              disabled={page >= totalPages || loading}
              onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
              className="inline-flex items-center gap-1 rounded-lg border border-stone-200 bg-white px-2.5 py-1 font-medium text-stone-700 hover:bg-stone-50 disabled:opacity-50"
            >
              Next <ChevronRight className="h-3.5 w-3.5" />
            </button>
          </div>
        </div>
      </div>

      {/* Grant Membership Modal */}
      {grantTarget && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4 backdrop-blur-sm">
          <div
            role="dialog"
            aria-modal="true"
            className="w-full max-w-md rounded-2xl border border-amber-300 bg-white p-6 shadow-xl"
          >
            <div className="flex items-start justify-between gap-3">
              <div>
                <h3 className="text-base font-bold text-[#480D0D]">Grant Membership</h3>
                <p className="mt-0.5 text-xs text-stone-600">
                  Update membership for <span className="font-semibold">{grantTarget.full_name}</span>
                </p>
              </div>
              <button
                type="button"
                onClick={() => setGrantTarget(null)}
                className="rounded-lg p-1 text-stone-400 hover:bg-stone-100 hover:text-stone-700"
              >
                <X className="h-4 w-4" />
              </button>
            </div>

            <form onSubmit={handleGrantSubmit} className="mt-4 space-y-4">
              {grantError && (
                <div className="rounded-xl border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-800">
                  {grantError}
                </div>
              )}

              <div>
                <label className="block text-xs font-semibold uppercase tracking-wider text-stone-600">
                  Membership Plan
                </label>
                <div className="mt-1.5 grid grid-cols-2 gap-2.5">
                  {(["personal", "business"] as const).map((pl) => (
                    <button
                      key={pl}
                      type="button"
                      onClick={() => setGrantPlan(pl)}
                      className={`rounded-xl border px-3 py-2 text-sm font-semibold capitalize transition ${
                        grantPlan === pl
                          ? "border-[#701414] bg-[#701414] text-white"
                          : "border-stone-200 bg-white text-stone-700 hover:bg-amber-50"
                      }`}
                    >
                      {planDisplayName(pl)}
                    </button>
                  ))}
                </div>
              </div>

              <div>
                <label className="block text-xs font-semibold uppercase tracking-wider text-stone-600">
                  Duration
                </label>
                <div className="mt-1.5 grid grid-cols-3 gap-2">
                  {(
                    [
                      { value: "monthly", label: "Monthly (30d)" },
                      { value: "yearly", label: "Yearly (365d)" },
                      { value: "custom", label: "Custom Days" },
                    ] as const
                  ).map((opt) => (
                    <button
                      key={opt.value}
                      type="button"
                      onClick={() => setGrantDuration(opt.value)}
                      className={`rounded-xl border px-2.5 py-2 text-xs font-semibold transition ${
                        grantDuration === opt.value
                          ? "border-amber-500 bg-amber-100 text-[#480D0D]"
                          : "border-stone-200 bg-white text-stone-700 hover:bg-stone-50"
                      }`}
                    >
                      {opt.label}
                    </button>
                  ))}
                </div>
              </div>

              {grantDuration === "custom" && (
                <div>
                  <label htmlFor="custom_days" className="block text-xs font-semibold text-stone-700">
                    Number of Days (whole number 1–3650)
                  </label>
                  <input
                    id="custom_days"
                    type="text"
                    inputMode="numeric"
                    value={customDays}
                    onChange={(e) => setCustomDays(e.target.value)}
                    placeholder="e.g. 45"
                    className="mt-1 w-full rounded-xl border border-stone-300 px-3 py-2 text-sm text-stone-900 focus:border-amber-500 focus:outline-none focus:ring-2 focus:ring-amber-200"
                  />
                </div>
              )}

              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setGrantTarget(null)}
                  className="rounded-xl border border-stone-200 bg-white px-4 py-2 text-xs font-semibold text-stone-700 hover:bg-stone-50"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={granting}
                  className="inline-flex items-center gap-1.5 rounded-xl bg-[#701414] px-4 py-2 text-xs font-semibold text-white hover:bg-[#480D0D] disabled:opacity-60"
                >
                  {granting ? "Granting..." : "Confirm & Grant"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* View / Edit User Settings Modal */}
      {settingsTarget && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4 backdrop-blur-sm">
          <div
            role="dialog"
            aria-modal="true"
            className="flex max-h-[90vh] w-full max-w-2xl flex-col overflow-hidden rounded-2xl border border-amber-300 bg-white shadow-xl"
          >
            <div className="flex items-center justify-between border-b border-stone-200 px-6 py-4">
              <div>
                <h3 className="text-base font-bold text-[#480D0D]">
                  {settingsTarget.full_name} — Organization Settings
                </h3>
                <p className="text-xs text-stone-500">{settingsTarget.email}</p>
              </div>
              <div className="flex items-center gap-2">
                {settingsData && !settingsEditing && (
                  <button
                    type="button"
                    onClick={() => {
                      setSettingsEditing(true);
                      setSettingsMessage(null);
                      setSettingsError(null);
                    }}
                    className="inline-flex items-center gap-1 rounded-lg bg-[#701414] px-3 py-1.5 text-xs font-semibold text-white hover:bg-[#480D0D]"
                  >
                    <Pencil className="h-3.5 w-3.5" />
                    Edit
                  </button>
                )}
                <button
                  type="button"
                  onClick={() => setSettingsTarget(null)}
                  className="rounded-lg p-1 text-stone-400 hover:bg-stone-100 hover:text-stone-700"
                  aria-label="Close settings modal"
                >
                  <X className="h-4 w-4" />
                </button>
              </div>
            </div>

            <div className="overflow-y-auto p-6">
              {settingsLoading ? (
                <div className="flex justify-center py-10">
                  <Loader2 className="h-6 w-6 animate-spin text-amber-700" />
                </div>
              ) : settingsData ? (
                <form onSubmit={handleSaveUserSettings} className="space-y-5">
                  {settingsMessage && (
                    <div className="flex items-center gap-2 rounded-xl border border-emerald-200 bg-emerald-50 px-3 py-2 text-xs text-emerald-900">
                      <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-700" />
                      {settingsMessage}
                    </div>
                  )}
                  {settingsError && (
                    <div role="alert" className="rounded-xl border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-800">
                      {settingsError}
                    </div>
                  )}

                  {/* Logo preview */}
                  <div className="flex items-center gap-4 rounded-xl border border-amber-200/80 bg-[#FAF3E3]/50 p-3.5">
                    {/* eslint-disable-next-line @next/next/no-img-element */}
                    <img
                      src={
                        settingsData.has_logo
                          ? `/api/admin/users/${encodeURIComponent(settingsTarget.id)}/settings/logo?t=${encodeURIComponent(settingsData.updated_at || "1")}`
                          : "/images/vjsp-logo.png"
                      }
                      alt={settingsData.organization_name}
                      className={`h-16 w-16 shrink-0 border border-stone-200 bg-white ${
                        settingsData.logo_shape === "square"
                          ? "rounded-lg object-cover"
                          : "rounded-full object-contain p-0.5"
                      }`}
                    />
                    <div className="text-xs text-stone-700">
                      <div className="font-semibold text-stone-900">{settingsData.organization_name}</div>
                      {settingsData.organization_name_hi && (
                        <div className="text-stone-600">{settingsData.organization_name_hi}</div>
                      )}
                      <div className="mt-1 flex flex-wrap gap-2 text-[11px] text-stone-500">
                        <span>Scope: {settingsData.branding_scope === "pdf_only" ? "PDF Only" : "Whole Site & PDFs"}</span>
                        <span>• Shape: {settingsData.logo_shape === "square" ? "Square" : "Circle"}</span>
                        {settingsData.updated_at && (
                          <span>• Updated: {new Date(settingsData.updated_at).toLocaleString()}</span>
                        )}
                      </div>
                    </div>
                  </div>

                  {/* Branding fields */}
                  <div className="grid gap-3 sm:grid-cols-2">
                    <div>
                      <label className="block text-xs font-semibold text-stone-700">Organization Name (English)</label>
                      <input
                        type="text"
                        disabled={!settingsEditing}
                        value={settingsData.organization_name}
                        onChange={(e) => setSettingsData({ ...settingsData, organization_name: e.target.value })}
                        className="mt-1 w-full rounded-lg border border-stone-300 px-3 py-2 text-sm disabled:bg-stone-50"
                      />
                    </div>
                    <div>
                      <label className="block text-xs font-semibold text-stone-700">Organization Name (Hindi)</label>
                      <input
                        type="text"
                        disabled={!settingsEditing}
                        value={settingsData.organization_name_hi || ""}
                        onChange={(e) => setSettingsData({ ...settingsData, organization_name_hi: e.target.value })}
                        className="mt-1 w-full rounded-lg border border-stone-300 px-3 py-2 text-sm disabled:bg-stone-50"
                      />
                    </div>
                    <div>
                      <label className="block text-xs font-semibold text-stone-700">Tagline</label>
                      <input
                        type="text"
                        disabled={!settingsEditing}
                        value={settingsData.tagline}
                        onChange={(e) => setSettingsData({ ...settingsData, tagline: e.target.value })}
                        className="mt-1 w-full rounded-lg border border-stone-300 px-3 py-2 text-sm disabled:bg-stone-50"
                      />
                    </div>
                    <div>
                      <label className="block text-xs font-semibold text-stone-700">Branding Scope</label>
                      <select
                        disabled={!settingsEditing}
                        value={settingsData.branding_scope}
                        onChange={(e) =>
                          setSettingsData({
                            ...settingsData,
                            branding_scope: e.target.value as BrandingScope,
                          })
                        }
                        className="mt-1 w-full rounded-lg border border-stone-300 px-3 py-2 text-sm disabled:bg-stone-50"
                      >
                        <option value="site_and_pdf">Whole Site &amp; PDFs</option>
                        <option value="pdf_only">Only for PDF</option>
                      </select>
                    </div>
                    <div className="sm:col-span-2">
                      <label className="block text-xs font-semibold text-stone-700">Address</label>
                      <input
                        type="text"
                        disabled={!settingsEditing}
                        value={settingsData.address}
                        onChange={(e) => setSettingsData({ ...settingsData, address: e.target.value })}
                        className="mt-1 w-full rounded-lg border border-stone-300 px-3 py-2 text-sm disabled:bg-stone-50"
                      />
                    </div>
                    <div>
                      <label className="block text-xs font-semibold text-stone-700">Phone</label>
                      <input
                        type="text"
                        disabled={!settingsEditing}
                        value={settingsData.phone}
                        onChange={(e) => setSettingsData({ ...settingsData, phone: e.target.value })}
                        className="mt-1 w-full rounded-lg border border-stone-300 px-3 py-2 text-sm disabled:bg-stone-50"
                      />
                    </div>
                    <div>
                      <label className="block text-xs font-semibold text-stone-700">Email</label>
                      <input
                        type="text"
                        disabled={!settingsEditing}
                        value={settingsData.email}
                        onChange={(e) => setSettingsData({ ...settingsData, email: e.target.value })}
                        className="mt-1 w-full rounded-lg border border-stone-300 px-3 py-2 text-sm disabled:bg-stone-50"
                      />
                    </div>
                    <div>
                      <label className="block text-xs font-semibold text-stone-700">Website</label>
                      <input
                        type="text"
                        disabled={!settingsEditing}
                        value={settingsData.website}
                        onChange={(e) => setSettingsData({ ...settingsData, website: e.target.value })}
                        className="mt-1 w-full rounded-lg border border-stone-300 px-3 py-2 text-sm disabled:bg-stone-50"
                      />
                    </div>
                    <div>
                      <label className="block text-xs font-semibold text-stone-700">Logo Shape</label>
                      <select
                        disabled={!settingsEditing}
                        value={settingsData.logo_shape || "circle"}
                        onChange={(e) =>
                          setSettingsData({
                            ...settingsData,
                            logo_shape: e.target.value as LogoShape,
                          })
                        }
                        className="mt-1 w-full rounded-lg border border-stone-300 px-3 py-2 text-sm disabled:bg-stone-50"
                      >
                        <option value="circle">Circle</option>
                        <option value="square">Square</option>
                      </select>
                    </div>
                  </div>

                  {/* Theme colors */}
                  <div className="grid gap-3 sm:grid-cols-3">
                    <div>
                      <label className="block text-xs font-semibold text-stone-700">Primary Color</label>
                      <input
                        type="color"
                        disabled={!settingsEditing}
                        value={settingsData.primary_color}
                        onChange={(e) => setSettingsData({ ...settingsData, primary_color: e.target.value })}
                        className="mt-1 h-9 w-full rounded border border-stone-300 disabled:opacity-70"
                      />
                    </div>
                    <div>
                      <label className="block text-xs font-semibold text-stone-700">Secondary Color</label>
                      <input
                        type="color"
                        disabled={!settingsEditing}
                        value={settingsData.secondary_color}
                        onChange={(e) => setSettingsData({ ...settingsData, secondary_color: e.target.value })}
                        className="mt-1 h-9 w-full rounded border border-stone-300 disabled:opacity-70"
                      />
                    </div>
                    <div>
                      <label className="block text-xs font-semibold text-stone-700">Accent Color</label>
                      <input
                        type="color"
                        disabled={!settingsEditing}
                        value={settingsData.accent_color}
                        onChange={(e) => setSettingsData({ ...settingsData, accent_color: e.target.value })}
                        className="mt-1 h-9 w-full rounded border border-stone-300 disabled:opacity-70"
                      />
                    </div>
                  </div>

                  {/* Calculation conventions */}
                  <div className="rounded-xl border border-stone-200 bg-stone-50/70 p-3.5">
                    <h4 className="mb-2 text-xs font-bold uppercase tracking-wider text-stone-600">
                      Calculation Conventions
                    </h4>
                    <div className="grid gap-3 sm:grid-cols-2">
                      <div>
                        <label className="block text-xs font-semibold text-stone-700">Ayanamsha</label>
                        <select
                          disabled={!settingsEditing}
                          value={settingsData.calculation_conventions.ayanamsha}
                          onChange={(e) =>
                            setSettingsData({
                              ...settingsData,
                              calculation_conventions: {
                                ...settingsData.calculation_conventions,
                                ayanamsha: e.target.value as OrganizationSettings["calculation_conventions"]["ayanamsha"],
                              },
                            })
                          }
                          className="mt-1 w-full rounded-lg border border-stone-300 bg-white px-3 py-1.5 text-sm disabled:bg-stone-50"
                        >
                          <option value="lahiri">Lahiri</option>
                          <option value="true_citra">True Citra</option>
                          <option value="raman">Raman</option>
                          <option value="kp">KP</option>
                          <option value="yukteshwar">Yukteshwar</option>
                        </select>
                      </div>
                      <div>
                        <label className="block text-xs font-semibold text-stone-700">House System</label>
                        <select
                          disabled={!settingsEditing}
                          value={settingsData.calculation_conventions.house_system}
                          onChange={(e) =>
                            setSettingsData({
                              ...settingsData,
                              calculation_conventions: {
                                ...settingsData.calculation_conventions,
                                house_system: e.target.value as OrganizationSettings["calculation_conventions"]["house_system"],
                              },
                            })
                          }
                          className="mt-1 w-full rounded-lg border border-stone-300 bg-white px-3 py-1.5 text-sm disabled:bg-stone-50"
                        >
                          <option value="whole_sign">Whole Sign</option>
                          <option value="equal_lagna">Equal Lagna</option>
                          <option value="bhava_chalit_sripati">Bhava Chalit (Sripati)</option>
                          <option value="placidus">Placidus</option>
                        </select>
                      </div>
                      <div>
                        <label className="block text-xs font-semibold text-stone-700">Lunar Node</label>
                        <select
                          disabled={!settingsEditing}
                          value={settingsData.calculation_conventions.lunar_node}
                          onChange={(e) =>
                            setSettingsData({
                              ...settingsData,
                              calculation_conventions: {
                                ...settingsData.calculation_conventions,
                                lunar_node: e.target.value as OrganizationSettings["calculation_conventions"]["lunar_node"],
                              },
                            })
                          }
                          className="mt-1 w-full rounded-lg border border-stone-300 bg-white px-3 py-1.5 text-sm disabled:bg-stone-50"
                        >
                          <option value="mean">Mean</option>
                          <option value="true">True</option>
                        </select>
                      </div>
                      <div>
                        <label className="block text-xs font-semibold text-stone-700">Chart Style</label>
                        <select
                          disabled={!settingsEditing}
                          value={settingsData.calculation_conventions.chart_style}
                          onChange={(e) =>
                            setSettingsData({
                              ...settingsData,
                              calculation_conventions: {
                                ...settingsData.calculation_conventions,
                                chart_style: e.target.value as OrganizationSettings["calculation_conventions"]["chart_style"],
                              },
                            })
                          }
                          className="mt-1 w-full rounded-lg border border-stone-300 bg-white px-3 py-1.5 text-sm disabled:bg-stone-50"
                        >
                          <option value="north_indian">North Indian</option>
                          <option value="south_indian">South Indian</option>
                        </select>
                      </div>
                    </div>
                  </div>

                  <div className="flex justify-end gap-2 pt-2">
                    {settingsEditing ? (
                      <>
                        <button
                          type="button"
                          onClick={() => {
                            setSettingsEditing(false);
                            openViewSettingsModal(settingsTarget);
                          }}
                          className="rounded-xl border border-stone-200 bg-white px-4 py-2 text-xs font-semibold text-stone-700 hover:bg-stone-50"
                        >
                          Cancel
                        </button>
                        <button
                          type="submit"
                          disabled={settingsSaving}
                          className="inline-flex items-center gap-1.5 rounded-xl bg-[#701414] px-4 py-2 text-xs font-semibold text-white hover:bg-[#480D0D] disabled:opacity-60"
                        >
                          <Save className="h-3.5 w-3.5" />
                          {settingsSaving ? "Saving..." : "Save Changes"}
                        </button>
                      </>
                    ) : (
                      <button
                        type="button"
                        onClick={() => setSettingsTarget(null)}
                        className="rounded-xl border border-stone-200 bg-white px-4 py-2 text-xs font-semibold text-stone-700 hover:bg-stone-50"
                      >
                        Close
                      </button>
                    )}
                  </div>
                </form>
              ) : (
                <div className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800">
                  {settingsError || "No settings available."}
                </div>
              )}
            </div>
          </div>
        </div>
      )}

      {/* Revoke Membership Confirmation Modal */}
      {revokeTarget && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4 backdrop-blur-sm">
          <div
            role="dialog"
            aria-modal="true"
            className="w-full max-w-sm rounded-2xl border border-amber-300 bg-white p-6 shadow-xl"
          >
            <h3 className="text-base font-bold text-[#480D0D]">Revoke Membership?</h3>
            <p className="mt-2 text-sm text-stone-600">
              Are you sure you want to revoke{" "}
              <span className="font-semibold text-stone-900">{revokeTarget.full_name}</span>&apos;s{" "}
              <span>{planDisplayName(revokeTarget.plan)}</span> membership and return them to the Free plan?
            </p>
            <div className="mt-5 flex justify-end gap-2">
              <button
                type="button"
                disabled={revoking}
                onClick={() => setRevokeTarget(null)}
                className="rounded-xl border border-stone-200 bg-white px-4 py-2 text-xs font-semibold text-stone-700 hover:bg-stone-50"
              >
                Cancel
              </button>
              <button
                type="button"
                disabled={revoking}
                onClick={handleRevokeConfirm}
                className="rounded-xl bg-red-600 px-4 py-2 text-xs font-semibold text-white hover:bg-red-700 disabled:opacity-60"
              >
                {revoking ? "Revoking..." : "Yes, Revoke to Free"}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

export default function AdminUsersPage() {
  return <AdminShell>{() => <AdminUsersContent />}</AdminShell>;
}

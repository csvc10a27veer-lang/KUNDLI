"use client";

import { useState } from "react";
import { CheckCircle2, ShieldAlert, Upload } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { api, ApiError } from "@/lib/api";
import type { OrganizationSettings, UserPublic } from "@/types";

function SettingsForm({
  user,
  initial,
  onSaved,
}: {
  user: UserPublic;
  initial: OrganizationSettings;
  onSaved: () => Promise<void>;
}) {
  const isAdmin = user.role === "admin";
  const [form, setForm] = useState<OrganizationSettings>(initial);
  const [saving, setSaving] = useState(false);
  const [uploadingLogo, setUploadingLogo] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!isAdmin) return;
    setSaving(true);
    setMessage(null);
    setError(null);
    try {
      const updated = await api.updateSettings({
        organization_name: form.organization_name,
        tagline: form.tagline,
        address: form.address,
        phone: form.phone,
        email: form.email,
        website: form.website,
        primary_color: form.primary_color,
        secondary_color: form.secondary_color,
        accent_color: form.accent_color,
        ai_explanations_enabled: form.ai_explanations_enabled,
        calculation_conventions: form.calculation_conventions,
      });
      setForm(updated);
      await onSaved();
      setMessage("Organization branding and calculation conventions saved.");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to save settings.");
    } finally {
      setSaving(false);
    }
  };

  const handleLogoUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file || !isAdmin) return;
    setUploadingLogo(true);
    setMessage(null);
    setError(null);
    try {
      const updated = await api.uploadLogo(file);
      setForm(updated);
      await onSaved();
      setMessage("Organization logo uploaded successfully.");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Logo upload failed.");
    } finally {
      setUploadingLogo(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-stone-900">
          Organization Branding &amp; Calculation Settings
        </h1>
        <p className="text-sm text-stone-600">
          Configure official logo, contact details, PDF colors, and Vedic astrology reviewer conventions.
        </p>
      </div>

      {!isAdmin && (
        <div className="flex items-center gap-2 rounded-xl border border-stone-200 bg-white px-4 py-3 text-sm text-stone-700">
          <ShieldAlert className="h-4 w-4 text-saffron" />
          Signed in as staff (read-only view). Only an administrator can modify organization settings.
        </div>
      )}

      {message && (
        <div className="flex items-center gap-2 rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-900">
          <CheckCircle2 className="h-4 w-4 text-emerald-700" />
          {message}
        </div>
      )}
      {error && (
        <div className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800">{error}</div>
      )}

      <form onSubmit={handleSave} className="space-y-6">
        {/* Branding & Logo */}
        <section className="rounded-2xl border border-stone-200 bg-white p-6 shadow-xs space-y-4">
          <h2 className="text-base font-semibold text-stone-900">Organization Identity &amp; PDF Branding</h2>

          <div className="flex flex-wrap items-center gap-4 rounded-xl border border-stone-200 bg-parchment p-4">
            {form.has_logo ? (
              // eslint-disable-next-line @next/next/no-img-element
              <img
                src={`/api/settings/logo?t=${form.updated_at || "1"}`}
                alt="Organization logo"
                className="h-16 w-16 rounded-lg border border-stone-200 bg-white object-contain p-1"
              />
            ) : (
              <div className="flex h-16 w-16 items-center justify-center rounded-lg border border-dashed border-stone-300 bg-white text-xs text-stone-400">
                No Logo
              </div>
            )}
            <div>
              <div className="text-sm font-medium text-stone-900">Organization Logo (PNG / JPEG / WEBP, max 2 MB)</div>
              <p className="text-xs text-stone-500">Appears on the login page, dashboard, and every PDF header.</p>
              {isAdmin && (
                <label className="mt-2 inline-flex cursor-pointer items-center gap-1.5 rounded-lg border border-stone-300 bg-white px-3 py-1.5 text-xs font-medium text-stone-800 hover:bg-stone-50">
                  <Upload className="h-3.5 w-3.5" />
                  {uploadingLogo ? "Uploading..." : "Upload Logo"}
                  <input type="file" accept="image/png,image/jpeg,image/webp" onChange={handleLogoUpload} className="hidden" />
                </label>
              )}
            </div>
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label className="block text-sm font-medium text-stone-800">Organization Name</label>
              <input
                type="text"
                disabled={!isAdmin}
                value={form.organization_name}
                onChange={(e) => setForm({ ...form, organization_name: e.target.value })}
                className="mt-1 w-full rounded-lg border border-stone-300 px-3 py-2 text-sm disabled:bg-stone-50"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-stone-800">Tagline (optional)</label>
              <input
                type="text"
                disabled={!isAdmin}
                value={form.tagline}
                onChange={(e) => setForm({ ...form, tagline: e.target.value })}
                placeholder="Leave blank if not applicable"
                className="mt-1 w-full rounded-lg border border-stone-300 px-3 py-2 text-sm disabled:bg-stone-50"
              />
            </div>
            <div className="sm:col-span-2">
              <label className="block text-sm font-medium text-stone-800">Address (shown on PDF header)</label>
              <input
                type="text"
                disabled={!isAdmin}
                value={form.address}
                onChange={(e) => setForm({ ...form, address: e.target.value })}
                placeholder="Official Prayagraj address"
                className="mt-1 w-full rounded-lg border border-stone-300 px-3 py-2 text-sm disabled:bg-stone-50"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-stone-800">Phone</label>
              <input
                type="text"
                disabled={!isAdmin}
                value={form.phone}
                onChange={(e) => setForm({ ...form, phone: e.target.value })}
                className="mt-1 w-full rounded-lg border border-stone-300 px-3 py-2 text-sm disabled:bg-stone-50"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-stone-800">Email</label>
              <input
                type="text"
                disabled={!isAdmin}
                value={form.email}
                onChange={(e) => setForm({ ...form, email: e.target.value })}
                className="mt-1 w-full rounded-lg border border-stone-300 px-3 py-2 text-sm disabled:bg-stone-50"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-stone-800">Website</label>
              <input
                type="text"
                disabled={!isAdmin}
                value={form.website}
                onChange={(e) => setForm({ ...form, website: e.target.value })}
                className="mt-1 w-full rounded-lg border border-stone-300 px-3 py-2 text-sm disabled:bg-stone-50"
              />
            </div>
            <div className="grid grid-cols-3 gap-2">
              <div>
                <label className="block text-xs font-medium text-stone-700">Primary</label>
                <input
                  type="color"
                  disabled={!isAdmin}
                  value={form.primary_color}
                  onChange={(e) => setForm({ ...form, primary_color: e.target.value })}
                  className="mt-1 h-9 w-full rounded border border-stone-300"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-stone-700">Secondary</label>
                <input
                  type="color"
                  disabled={!isAdmin}
                  value={form.secondary_color}
                  onChange={(e) => setForm({ ...form, secondary_color: e.target.value })}
                  className="mt-1 h-9 w-full rounded border border-stone-300"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-stone-700">Accent Fill</label>
                <input
                  type="color"
                  disabled={!isAdmin}
                  value={form.accent_color}
                  onChange={(e) => setForm({ ...form, accent_color: e.target.value })}
                  className="mt-1 h-9 w-full rounded border border-stone-300"
                />
              </div>
            </div>
          </div>
        </section>

        {/* Vedic Astrology Conventions */}
        <section className="rounded-2xl border border-stone-200 bg-white p-6 shadow-xs space-y-4">
          <h2 className="text-base font-semibold text-stone-900">Vedic Astrology Calculation Conventions</h2>
          <p className="text-xs text-stone-600">
            All numerical planetary positions, houses, and dashas are computed deterministically by the Python calculation service.
          </p>

          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            <div>
              <label className="block text-sm font-medium text-stone-800">Ayanamsha</label>
              <select
                disabled={!isAdmin}
                value={form.calculation_conventions.ayanamsha}
                onChange={(e) =>
                  setForm({
                    ...form,
                    calculation_conventions: {
                      ...form.calculation_conventions,
                      ayanamsha: e.target.value as OrganizationSettings["calculation_conventions"]["ayanamsha"],
                    },
                  })
                }
                className="mt-1 w-full rounded-lg border border-stone-300 bg-white px-3 py-2 text-sm disabled:bg-stone-50"
              >
                <option value="lahiri">Lahiri (Chitra Paksha)</option>
                <option value="true_citra">True Citra (Spica at 180°)</option>
                <option value="raman">B.V. Raman</option>
                <option value="kp">Krishnamurti (KP)</option>
                <option value="yukteshwar">Sri Yukteshwar</option>
              </select>
            </div>

            <div>
              <label className="block text-sm font-medium text-stone-800">House System</label>
              <select
                disabled={!isAdmin}
                value={form.calculation_conventions.house_system}
                onChange={(e) =>
                  setForm({
                    ...form,
                    calculation_conventions: {
                      ...form.calculation_conventions,
                      house_system: e.target.value as OrganizationSettings["calculation_conventions"]["house_system"],
                    },
                  })
                }
                className="mt-1 w-full rounded-lg border border-stone-300 bg-white px-3 py-2 text-sm disabled:bg-stone-50"
              >
                <option value="whole_sign">Whole Sign (Rashi Bhava)</option>
                <option value="equal_lagna">Equal House from Ascendant</option>
                <option value="bhava_chalit_sripati">Sripati / Bhava Chalit</option>
                <option value="placidus">Placidus (KP)</option>
              </select>
            </div>

            <div>
              <label className="block text-sm font-medium text-stone-800">Lunar Node (Rahu/Ketu)</label>
              <select
                disabled={!isAdmin}
                value={form.calculation_conventions.lunar_node}
                onChange={(e) =>
                  setForm({
                    ...form,
                    calculation_conventions: {
                      ...form.calculation_conventions,
                      lunar_node: e.target.value as "mean" | "true",
                    },
                  })
                }
                className="mt-1 w-full rounded-lg border border-stone-300 bg-white px-3 py-2 text-sm disabled:bg-stone-50"
              >
                <option value="mean">Mean Node</option>
                <option value="true">True (Osculating) Node</option>
              </select>
            </div>

            <div>
              <label className="block text-sm font-medium text-stone-800">Dasha Year Length</label>
              <select
                disabled={!isAdmin}
                value={form.calculation_conventions.dasha_year_days}
                onChange={(e) =>
                  setForm({
                    ...form,
                    calculation_conventions: {
                      ...form.calculation_conventions,
                      dasha_year_days: e.target.value as "365.2425" | "365.25" | "360",
                    },
                  })
                }
                className="mt-1 w-full rounded-lg border border-stone-300 bg-white px-3 py-2 text-sm disabled:bg-stone-50"
              >
                <option value="365.2425">Gregorian Solar Year (365.2425 days)</option>
                <option value="365.25">Julian Year (365.25 days)</option>
                <option value="360">Savana Year (360 days)</option>
              </select>
            </div>

            <div>
              <label className="block text-sm font-medium text-stone-800">Chart Style</label>
              <select
                disabled={!isAdmin}
                value={form.calculation_conventions.chart_style}
                onChange={(e) =>
                  setForm({
                    ...form,
                    calculation_conventions: {
                      ...form.calculation_conventions,
                      chart_style: e.target.value as "north_indian" | "south_indian",
                    },
                  })
                }
                className="mt-1 w-full rounded-lg border border-stone-300 bg-white px-3 py-2 text-sm disabled:bg-stone-50"
              >
                <option value="north_indian">North Indian (Diamond)</option>
                <option value="south_indian">South Indian (Fixed Sign Grid)</option>
              </select>
            </div>
          </div>

          <div className="space-y-3 rounded-xl border border-amber-200 bg-amber-50/60 p-4">
            <label className="flex items-center gap-2 text-sm font-medium text-stone-900">
              <input
                type="checkbox"
                disabled={!isAdmin}
                checked={form.calculation_conventions.reviewer_confirmed}
                onChange={(e) =>
                  setForm({
                    ...form,
                    calculation_conventions: {
                      ...form.calculation_conventions,
                      reviewer_confirmed: e.target.checked,
                    },
                  })
                }
              />
              Vedic Astrology Reviewer Confirmed These Conventions &amp; Reference Charts
            </label>
            <div className="grid gap-3 sm:grid-cols-2">
              <input
                type="text"
                disabled={!isAdmin}
                value={form.calculation_conventions.reviewer_name}
                onChange={(e) =>
                  setForm({
                    ...form,
                    calculation_conventions: {
                      ...form.calculation_conventions,
                      reviewer_name: e.target.value,
                    },
                  })
                }
                placeholder="Reviewer Name / Acharya"
                className="rounded-lg border border-stone-300 bg-white px-3 py-1.5 text-sm disabled:bg-stone-50"
              />
              <input
                type="text"
                disabled={!isAdmin}
                value={form.calculation_conventions.reviewer_notes}
                onChange={(e) =>
                  setForm({
                    ...form,
                    calculation_conventions: {
                      ...form.calculation_conventions,
                      reviewer_notes: e.target.value,
                    },
                  })
                }
                placeholder="Reviewer verification notes"
                className="rounded-lg border border-stone-300 bg-white px-3 py-1.5 text-sm disabled:bg-stone-50"
              />
            </div>
          </div>

          <label className="flex items-center gap-2 text-sm text-stone-700">
            <input
              type="checkbox"
              disabled={!isAdmin}
              checked={form.ai_explanations_enabled}
              onChange={(e) => setForm({ ...form, ai_explanations_enabled: e.target.checked })}
            />
            Allow optional AI plain-language explanations (disabled by default; strictly separate from deterministic chart math)
          </label>
        </section>

        {isAdmin && (
          <div className="flex justify-end">
            <button
              type="submit"
              disabled={saving}
              className="rounded-xl bg-terracotta px-6 py-2.5 text-sm font-semibold text-white shadow-xs hover:bg-stone-900 disabled:opacity-60"
            >
              {saving ? "Saving..." : "Save Settings"}
            </button>
          </div>
        )}
      </form>
    </div>
  );
}

export default function SettingsPage() {
  return (
    <AppShell>
      {({ user, orgSettings, refreshSettings }) => (
        <SettingsForm user={user} initial={orgSettings} onSaved={refreshSettings} />
      )}
    </AppShell>
  );
}

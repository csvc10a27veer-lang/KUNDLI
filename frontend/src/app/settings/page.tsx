"use client";

import { useEffect, useRef, useState } from "react";
import { CheckCircle2, Circle, FileText, Globe, RotateCcw, ShieldAlert, Square, Trash2, Upload } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { api, ApiError } from "@/lib/api";
import type { BrandingScope, LogoShape, OrganizationSettings, UserPublic } from "@/types";

const ALLOWED_LOGO_TYPES = new Set(["image/png", "image/jpeg", "image/webp"]);
const MAX_LOGO_BYTES = 2 * 1024 * 1024;

function buildFormFromSaved(saved: OrganizationSettings): OrganizationSettings {
  if (saved.branding_scope === "pdf_only") {
    return {
      ...saved,
      organization_name: saved.pdf_organization_name || saved.organization_name,
      organization_name_hi: saved.pdf_organization_name_hi || saved.organization_name_hi || "",
      tagline: saved.pdf_tagline,
      address: saved.pdf_address,
      phone: saved.pdf_phone,
      email: saved.pdf_email,
      logo_shape: saved.pdf_logo_shape || saved.logo_shape || "circle",
    };
  }
  return {
    ...saved,
    organization_name_hi: saved.organization_name_hi || "",
    logo_shape: saved.logo_shape || "circle",
  };
}

function SettingsForm({
  user,
  initial,
  onSaved,
}: {
  user: UserPublic;
  initial: OrganizationSettings;
  onSaved: () => Promise<void>;
}) {
  const isAdmin = user.role === "admin" || user.role === "user";
  const isPersonalAccount = user.role === "user";
  const [form, setForm] = useState<OrganizationSettings>(() => buildFormFromSaved(initial));
  const [saving, setSaving] = useState(false);
  const [pendingLogoFile, setPendingLogoFile] = useState<File | null>(null);
  const [pendingLogoPreviewUrl, setPendingLogoPreviewUrl] = useState<string | null>(null);
  const [clearLogoRequested, setClearLogoRequested] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const fileInputRef = useRef<HTMLInputElement | null>(null);

  useEffect(() => {
    return () => {
      if (pendingLogoPreviewUrl) {
        URL.revokeObjectURL(pendingLogoPreviewUrl);
      }
    };
  }, [pendingLogoPreviewUrl]);

  const savedCustomLogoActive =
    initial.branding_scope === "pdf_only"
      ? !initial.pdf_logo_cleared && (initial.pdf_has_logo || initial.has_logo)
      : initial.has_logo;

  const savedLogoUrl =
    initial.branding_scope === "pdf_only"
      ? `/api/settings/logo?scope=pdf&t=${encodeURIComponent(initial.updated_at || "1")}`
      : `/api/settings/logo?t=${encodeURIComponent(initial.updated_at || "1")}`;

  const previewLogoSrc = pendingLogoPreviewUrl
    ? pendingLogoPreviewUrl
    : clearLogoRequested
      ? "/images/vjsp-logo.png?v=2"
      : savedCustomLogoActive
        ? savedLogoUrl
        : "/images/vjsp-logo.png?v=2";

  const logoStatusText = pendingLogoPreviewUrl
    ? "New logo selected — original stays active until you click Save Settings."
    : clearLogoRequested
      ? "Logo clear selected — original logo stays active until you click Save Settings."
      : savedCustomLogoActive
        ? "Custom logo active"
        : "Original default logo active";

  const resetStagedLogo = () => {
    if (pendingLogoPreviewUrl) {
      URL.revokeObjectURL(pendingLogoPreviewUrl);
    }
    setPendingLogoFile(null);
    setPendingLogoPreviewUrl(null);
    setClearLogoRequested(false);
    if (fileInputRef.current) {
      fileInputRef.current.value = "";
    }
  };

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!isAdmin) return;
    setSaving(true);
    setMessage(null);
    setError(null);
    try {
      const scope: BrandingScope = form.branding_scope;
      if (pendingLogoFile) {
        await api.uploadLogo(pendingLogoFile, scope);
      } else if (clearLogoRequested) {
        await api.clearLogo(scope);
      }

      const updated = await api.updateSettings({
        organization_name: form.organization_name,
        organization_name_hi: form.organization_name_hi || "",
        tagline: form.tagline,
        address: form.address,
        phone: form.phone,
        email: form.email,
        website: form.website,
        primary_color: form.primary_color,
        secondary_color: form.secondary_color,
        accent_color: form.accent_color,
        logo_shape: form.logo_shape,
        branding_scope: scope,
        ai_explanations_enabled: form.ai_explanations_enabled,
        calculation_conventions: form.calculation_conventions,
      });

      resetStagedLogo();
      setForm(buildFormFromSaved(updated));
      await onSaved();
      setMessage(
        scope === "pdf_only"
          ? "Saved for generated PDFs only. Whole site branding stayed unchanged."
          : "Saved across the whole site and generated PDFs."
      );
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to save settings.");
    } finally {
      setSaving(false);
    }
  };

  const handleLogoSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file || !isAdmin) return;
    setMessage(null);
    setError(null);

    if (!ALLOWED_LOGO_TYPES.has(file.type)) {
      setError("Please select a PNG, JPEG, or WEBP logo image.");
      e.target.value = "";
      return;
    }
    if (file.size === 0 || file.size > MAX_LOGO_BYTES) {
      setError("Logo file must be non-empty and under 2 MB.");
      e.target.value = "";
      return;
    }

    if (pendingLogoPreviewUrl) {
      URL.revokeObjectURL(pendingLogoPreviewUrl);
    }
    setPendingLogoFile(file);
    setPendingLogoPreviewUrl(URL.createObjectURL(file));
    setClearLogoRequested(false);
    e.target.value = "";
  };

  const handleStageClearLogo = () => {
    if (!isAdmin) return;
    setMessage(null);
    setError(null);
    if (pendingLogoPreviewUrl) {
      URL.revokeObjectURL(pendingLogoPreviewUrl);
    }
    setPendingLogoFile(null);
    setPendingLogoPreviewUrl(null);
    setClearLogoRequested(true);
    if (fileInputRef.current) {
      fileInputRef.current.value = "";
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-stone-900">
          Organization Branding &amp; Calculation Settings
        </h1>
        <p className="text-sm text-stone-600">
          Configure logo, organization details, apply scope (PDF only or whole site), and Vedic calculation conventions.
        </p>
      </div>

      {isPersonalAccount && (
        <div className="flex items-center gap-2 rounded-xl border border-amber-200 bg-amber-50/80 px-4 py-3 text-sm text-[#480D0D]">
          <Globe className="h-4 w-4 shrink-0 text-amber-800" />
          These branding and calculation settings apply only to your own account and your generated Kundli PDFs.
        </div>
      )}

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
        <section className="rounded-2xl border border-stone-200 bg-white p-6 shadow-xs space-y-5">
          <h2 className="text-base font-semibold text-stone-900">Organization Identity &amp; PDF Branding</h2>

          {/* Scope selector: PDF only vs Whole site + PDF */}
          <div className="space-y-2">
            <label className="block text-sm font-medium text-stone-800">Apply Logo &amp; Organization Details To</label>
            <div className="grid gap-3 sm:grid-cols-2">
              <button
                type="button"
                disabled={!isAdmin}
                onClick={() => setForm({ ...form, branding_scope: "site_and_pdf" })}
                className={`flex items-start gap-3 rounded-xl border p-3.5 text-left transition ${form.branding_scope === "site_and_pdf"
                  ? "border-amber-500 bg-amber-50/70 ring-1 ring-amber-400"
                  : "border-stone-200 bg-white hover:bg-stone-50"
                  } disabled:cursor-not-allowed disabled:opacity-70`}
              >
                <Globe className="mt-0.5 h-4 w-4 shrink-0 text-amber-800" />
                <div>
                  <div className="text-sm font-semibold text-stone-900">Whole Site &amp; PDFs</div>
                  <p className="mt-0.5 text-xs text-stone-600">
                    Updates logo, organization name, phone, and email on the whole website and all generated PDFs when saved.
                  </p>
                </div>
              </button>

              <button
                type="button"
                disabled={!isAdmin}
                onClick={() => setForm({ ...form, branding_scope: "pdf_only" })}
                className={`flex items-start gap-3 rounded-xl border p-3.5 text-left transition ${form.branding_scope === "pdf_only"
                  ? "border-amber-500 bg-amber-50/70 ring-1 ring-amber-400"
                  : "border-stone-200 bg-white hover:bg-stone-50"
                  } disabled:cursor-not-allowed disabled:opacity-70`}
              >
                <FileText className="mt-0.5 h-4 w-4 shrink-0 text-amber-800" />
                <div>
                  <div className="text-sm font-semibold text-stone-900">Only for PDF</div>
                  <p className="mt-0.5 text-xs text-stone-600">
                    Updates logo, organization name, phone, and email only in generated PDFs; website stays unchanged when saved.
                  </p>
                </div>
              </button>
            </div>
            {form.branding_scope === "pdf_only" && (
              <p className="text-xs text-stone-600">
                Website keeps: <span className="font-medium text-stone-800">{initial.organization_name}</span>
                {initial.phone ? ` • ${initial.phone}` : ""}
                {initial.email ? ` • ${initial.email}` : ""}
              </p>
            )}
          </div>

          <div className="flex flex-wrap items-center gap-4 rounded-xl border border-stone-200 bg-parchment p-4">
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img
              src={previewLogoSrc}
              alt="Logo preview"
              className={`h-16 w-16 shrink-0 border border-stone-200 bg-white ${
                form.logo_shape === "square"
                  ? "rounded-lg object-cover"
                  : "rounded-full object-contain p-0.5"
              }`}
            />
            <div className="min-w-0 flex-1">
              <div className="text-sm font-medium text-stone-900">Organization Logo (PNG / JPEG / WEBP, max 2 MB)</div>
              <p className="text-xs text-stone-600">{logoStatusText}</p>
              {isAdmin && (
                <div className="mt-2 flex flex-wrap items-center gap-2">
                  <label className="inline-flex cursor-pointer items-center gap-1.5 rounded-lg border border-stone-300 bg-white px-3 py-1.5 text-xs font-medium text-stone-800 hover:bg-stone-50">
                    <Upload className="h-3.5 w-3.5" />
                    Choose Logo
                    <input
                      ref={fileInputRef}
                      type="file"
                      accept="image/png,image/jpeg,image/webp"
                      onChange={handleLogoSelect}
                      className="hidden"
                    />
                  </label>

                  <div className="inline-flex rounded-lg border border-stone-300 bg-white p-0.5" role="group" aria-label="Logo shape">
                    {(
                      [
                        { value: "circle", label: "Circle", Icon: Circle },
                        { value: "square", label: "Square", Icon: Square },
                      ] as { value: LogoShape; label: string; Icon: typeof Circle }[]
                    ).map(({ value, label, Icon }) => {
                      const active = form.logo_shape === value;
                      return (
                        <button
                          key={value}
                          type="button"
                          onClick={() => setForm({ ...form, logo_shape: value })}
                          className={`inline-flex items-center gap-1 rounded-md px-2.5 py-1 text-xs font-medium transition ${
                            active
                              ? "bg-amber-200 text-stone-950 font-semibold"
                              : "text-stone-600 hover:bg-stone-50 hover:text-stone-900"
                          }`}
                        >
                          <Icon className="h-3.5 w-3.5" />
                          {label}
                        </button>
                      );
                    })}
                  </div>

                  {(pendingLogoPreviewUrl || savedCustomLogoActive) && !clearLogoRequested && (
                    <button
                      type="button"
                      onClick={handleStageClearLogo}
                      className="inline-flex items-center gap-1.5 rounded-lg border border-red-200 bg-white px-3 py-1.5 text-xs font-medium text-red-700 hover:bg-red-50"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                      Clear Logo
                    </button>
                  )}

                  {(pendingLogoFile !== null || clearLogoRequested) && (
                    <button
                      type="button"
                      onClick={resetStagedLogo}
                      className="inline-flex items-center gap-1.5 rounded-lg border border-stone-300 bg-white px-3 py-1.5 text-xs font-medium text-stone-700 hover:bg-stone-50"
                    >
                      <RotateCcw className="h-3.5 w-3.5" />
                      Keep Original
                    </button>
                  )}
                </div>
              )}
            </div>
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label className="block text-sm font-medium text-stone-800">Organization Name (English)</label>
              <input
                type="text"
                disabled={!isAdmin}
                value={form.organization_name}
                onChange={(e) => setForm({ ...form, organization_name: e.target.value })}
                className="mt-1 w-full rounded-lg border border-stone-300 px-3 py-2 text-sm disabled:bg-stone-50"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-stone-800">
                Organization Name (Hindi)
                <span className="ml-1 text-[11px] font-normal text-stone-500">auto-updates on save</span>
              </label>
              <input
                type="text"
                disabled={!isAdmin}
                value={form.organization_name_hi || ""}
                onChange={(e) => setForm({ ...form, organization_name_hi: e.target.value })}
                placeholder="Auto-generated from English name on save"
                className="mt-1 w-full rounded-lg border border-stone-300 px-3 py-2 text-sm disabled:bg-stone-50"
                style={{ fontFamily: "var(--font-devanagari), sans-serif" }}
              />
            </div>
            <div className="sm:col-span-2">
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

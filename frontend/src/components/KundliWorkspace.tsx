"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import {
  AlertCircle,
  AlertTriangle,
  ArrowRight,
  BookmarkPlus,
  Calendar,
  CheckCircle2,
  ChevronDown,
  Clock,
  Download,
  ExternalLink,
  Languages,
  MapPin,
  RefreshCw,
  RotateCcw,
  Search,
  Send,
  User,
  X,
} from "lucide-react";
import { ConfirmDialog } from "@/components/ConfirmDialog";
import { api, ApiError } from "@/lib/api";
import { filterReportLanguages, getLanguageDisplay, LANGUAGE_BY_CODE } from "@/lib/languages";
import { sharePdfToWhatsApp } from "@/lib/whatsapp";
import type {
  BirthLocationInput,
  BirthTimeStatus,
  GenderOption,
  GenerateKundliResponse,
  LocationCandidate,
  OrganizationSettings,
  ReportLanguage,
  SavedKundliSummary,
  ServerCapabilities,
  UserPublic,
} from "@/types";

const EMPTY_LOCATION: BirthLocationInput = {
  display_name: "",
  city: "",
  state: "",
  country: "",
  latitude: 0,
  longitude: 0,
  timezone: "",
};

interface KundliWorkspaceProps {
  user: UserPublic;
  orgSettings: OrganizationSettings;
}

const HOURS_12 = Array.from({ length: 12 }, (_, i) => String(i + 1).padStart(2, "0"));
const MINUTES_60 = Array.from({ length: 60 }, (_, i) => String(i).padStart(2, "0"));

function to24HourTime(hour12: string, minute: string, second: string, period: "AM" | "PM"): string | null {
  if (!hour12 && !minute) return null;
  if (!hour12 || !minute) return null;
  let h = Number(hour12);
  if (period === "AM") {
    if (h === 12) h = 0;
  } else {
    if (h !== 12) h += 12;
  }
  return `${String(h).padStart(2, "0")}:${minute}:${second || "00"}`;
}

function parseManualBirthDate(raw: string): string | null {
  const cleaned = raw.trim();
  if (!cleaned) return null;
  const match = cleaned.match(/^(\d{1,2})[\/.\-](\d{1,2})[\/.\-](\d{4})$/);
  if (!match) return null;
  const day = Number(match[1]);
  const month = Number(match[2]);
  const year = Number(match[3]);
  if (year < 1800 || year > 2150 || month < 1 || month > 12 || day < 1 || day > 31) {
    return null;
  }
  const dt = new Date(Date.UTC(year, month - 1, day));
  if (dt.getUTCFullYear() !== year || dt.getUTCMonth() !== month - 1 || dt.getUTCDate() !== day) {
    return null;
  }
  return `${String(year).padStart(4, "0")}-${String(month).padStart(2, "0")}-${String(day).padStart(2, "0")}`;
}

function formatIsoToDisplayDate(iso: string): string {
  const m = iso.match(/^(\d{4})-(\d{2})-(\d{2})$/);
  if (!m) return "";
  return `${m[3]}/${m[2]}/${m[1]}`;
}

export function KundliWorkspace({ user, orgSettings }: KundliWorkspaceProps) {
  // Birth form inputs (never cached in browser storage)
  const [personName, setPersonName] = useState("");
  const [gender, setGender] = useState<GenderOption>("male");
  const [reportLanguage, setReportLanguage] = useState<ReportLanguage | null>(null);
  const [languageQuery, setLanguageQuery] = useState("");
  const [languageDropdownOpen, setLanguageDropdownOpen] = useState(false);
  const languageBoxRef = useRef<HTMLDivElement | null>(null);
  const [birthDate, setBirthDate] = useState("");
  const [birthDateText, setBirthDateText] = useState("");
  const datePickerRef = useRef<HTMLInputElement | null>(null);
  const [birthTimeStatus, setBirthTimeStatus] = useState<BirthTimeStatus>("exact");
  const [birthHour12, setBirthHour12] = useState("");
  const [birthMinute, setBirthMinute] = useState("");
  const [birthSecond, setBirthSecond] = useState("00");
  const [birthPeriod, setBirthPeriod] = useState<"AM" | "PM">("AM");
  const [placeQuery, setPlaceQuery] = useState("");
  const [placeCandidates, setPlaceCandidates] = useState<LocationCandidate[]>([]);
  const [placeWarnings, setPlaceWarnings] = useState<string[]>([]);
  const [searchingPlace, setSearchingPlace] = useState(false);
  const [selectedLocation, setSelectedLocation] = useState<BirthLocationInput>(EMPTY_LOCATION);
  const [hasSelectedLocation, setHasSelectedLocation] = useState(false);
  const [editingLocationManually, setEditingLocationManually] = useState(false);

  // Generation & preview state
  const [formError, setFormError] = useState<string | null>(null);
  const [generating, setGenerating] = useState(false);
  const [generated, setGenerated] = useState<GenerateKundliResponse | null>(null);
  const [savedRecord, setSavedRecord] = useState<SavedKundliSummary | null>(null);

  // Recent saved summary
  const [recent, setRecent] = useState<SavedKundliSummary[]>([]);
  const [totalSaved, setTotalSaved] = useState(0);

  // Modals & WhatsApp state
  const [clearConfirmOpen, setClearConfirmOpen] = useState(false);
  const [saveDialogOpen, setSaveDialogOpen] = useState(false);
  const [saveNameInput, setSaveNameInput] = useState("");
  const [saveError, setSaveError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  const [capabilities, setCapabilities] = useState<ServerCapabilities | null>(null);
  const [whatsappBanner, setWhatsappBanner] = useState<{ method: string; message: string } | null>(null);
  const [sharingWa, setSharingWa] = useState(false);

  const [waBizModalOpen, setWaBizModalOpen] = useState(false);
  const [waPhone, setWaPhone] = useState("");
  const [waConsent, setWaConsent] = useState(false);
  const [waBizError, setWaBizError] = useState<string | null>(null);

  const previewRef = useRef<HTMLElement | null>(null);

  const loadRecent = () => {
    api
      .listKundlis({ sort_by: "created_at", sort_order: "desc", limit: 4 })
      .then((res) => {
        setRecent(res.items);
        setTotalSaved(res.total);
      })
      .catch(() => { });
  };

  useEffect(() => {
    api.getCapabilities().then(setCapabilities).catch(() => { });
    loadRecent();
  }, []);

  useEffect(() => {
    const handleOutsideClick = (e: MouseEvent) => {
      if (languageBoxRef.current && !languageBoxRef.current.contains(e.target as Node)) {
        setLanguageDropdownOpen(false);
        setLanguageQuery("");
      }
    };
    document.addEventListener("mousedown", handleOutsideClick);
    return () => document.removeEventListener("mousedown", handleOutsideClick);
  }, []);

  // Debounced typeahead search when typing in "Start typing a city"
  useEffect(() => {
    const trimmed = placeQuery.trim();
    if (trimmed.length < 3 || (hasSelectedLocation && trimmed === selectedLocation.city)) {
      return;
    }
    const timer = setTimeout(async () => {
      setSearchingPlace(true);
      try {
        const res = await api.searchLocations(trimmed);
        setPlaceCandidates(res.results);
        setPlaceWarnings(res.warnings);
      } catch {
        // Silent during typeahead; explicit Find button shows errors
      } finally {
        setSearchingPlace(false);
      }
    }, 350);
    return () => clearTimeout(timer);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [placeQuery]);

  const handlePlaceSearch = async () => {
    setFormError(null);
    setPlaceWarnings([]);
    if (placeQuery.trim().length < 2) {
      setFormError("Enter at least 2 characters to search for a birthplace.");
      return;
    }
    setSearchingPlace(true);
    try {
      const res = await api.searchLocations(placeQuery.trim());
      setPlaceCandidates(res.results);
      setPlaceWarnings(res.warnings);
      if (res.results.length === 0) {
        setPlaceWarnings(["No matching place found. Try another spelling or enter details manually."]);
      }
    } catch (err) {
      setFormError(err instanceof ApiError ? err.message : "Birthplace search failed.");
    } finally {
      setSearchingPlace(false);
    }
  };

  const selectCandidate = (c: LocationCandidate) => {
    setSelectedLocation({
      display_name: c.display_name,
      city: c.city,
      state: c.state,
      country: c.country,
      latitude: c.latitude,
      longitude: c.longitude,
      timezone: c.timezone,
    });
    setPlaceQuery(c.city);
    setHasSelectedLocation(true);
    setEditingLocationManually(false);
    setPlaceCandidates([]);
  };

  const validateAndGenerate = async (e: React.FormEvent) => {
    e.preventDefault();
    setFormError(null);
    setWhatsappBanner(null);

    if (personName.trim().length < 2) {
      setFormError("Full name is required (at least 2 characters).");
      return;
    }
    const resolvedBirthDate = parseManualBirthDate(birthDateText) || birthDate;
    if (!birthDateText.trim() && !birthDate) {
      setFormError("Birth date is required.");
      return;
    }
    if (!resolvedBirthDate) {
      setFormError("Please enter a valid birth date in DD/MM/YYYY format (year 1800–2150).");
      return;
    }

    if ((birthHour12 && !birthMinute) || (!birthHour12 && birthMinute)) {
      setFormError("Please select both hour and minute for birth time, or leave both blank if unknown.");
      return;
    }

    const formatted24Time = to24HourTime(birthHour12, birthMinute, birthSecond, birthPeriod);
    // Treat blank birth time as unknown automatically if user didn't enter a time
    const effectiveStatus: BirthTimeStatus =
      birthTimeStatus === "unknown" || !formatted24Time ? "unknown" : birthTimeStatus;

    if (!hasSelectedLocation || !selectedLocation.city.trim() || !selectedLocation.country.trim() || !selectedLocation.timezone.trim()) {
      setFormError("Please search and select a valid birthplace (with coordinates and time zone).");
      return;
    }

    if (!reportLanguage) {
      setFormError("Please select a report language (Hindi or English).");
      return;
    }

    if (generated?.temp_id && !savedRecord) {
      api.discardTempKundli(generated.temp_id).catch(() => { });
    }

    setGenerating(true);
    setSavedRecord(null);
    try {
      const res = await api.generateKundli({
        person_name: personName.trim(),
        gender,
        language: reportLanguage,
        birth_date: resolvedBirthDate,
        birth_time: effectiveStatus === "unknown" ? null : formatted24Time,
        birth_time_status: effectiveStatus,
        location: {
          ...selectedLocation,
          display_name:
            selectedLocation.display_name ||
            [selectedLocation.city, selectedLocation.state, selectedLocation.country].filter(Boolean).join(", "),
        },
        reference_number: "",
        notes: "",
      });
      setGenerated(res);
      setSaveNameInput(res.suggested_saved_name);
      setTimeout(() => {
        previewRef.current?.scrollIntoView({ behavior: "smooth", block: "start" });
      }, 100);
    } catch (err) {
      setFormError(err instanceof ApiError ? err.message : "Failed to generate Kundli PDF.");
    } finally {
      setGenerating(false);
    }
  };

  const executeClearAll = async () => {
    if (generated?.temp_id && !savedRecord) {
      try {
        await api.discardTempKundli(generated.temp_id);
      } catch {
        // Ignore cleanup failure
      }
    }
    setPersonName("");
    setGender("male");
    setReportLanguage(null);
    setLanguageQuery("");
    setLanguageDropdownOpen(false);
    setBirthDate("");
    setBirthDateText("");
    setBirthTimeStatus("exact");
    setBirthHour12("");
    setBirthMinute("");
    setBirthSecond("00");
    setBirthPeriod("AM");
    setPlaceQuery("");
    setPlaceCandidates([]);
    setPlaceWarnings([]);
    setSelectedLocation(EMPTY_LOCATION);
    setHasSelectedLocation(false);
    setEditingLocationManually(false);
    setFormError(null);
    setGenerated(null);
    setSavedRecord(null);
    setSaveNameInput("");
    setSaveError(null);
    setWhatsappBanner(null);
    setClearConfirmOpen(false);
  };

  const handleClearAllClick = () => {
    if (generated && !savedRecord) {
      setClearConfirmOpen(true);
    } else {
      executeClearAll();
    }
  };

  const handleSaveKundli = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!generated) return;
    setSaveError(null);
    if (!saveNameInput.trim()) {
      setSaveError("Please enter a name for the saved Kundli.");
      return;
    }
    setSaving(true);
    try {
      const saved = await api.saveKundli(generated.temp_id, saveNameInput.trim());
      setSavedRecord(saved);
      setSaveDialogOpen(false);
      loadRecent();
    } catch (err) {
      setSaveError(err instanceof ApiError ? err.message : "Could not save Kundli.");
    } finally {
      setSaving(false);
    }
  };

  const activePdfUrl = savedRecord
    ? `/api/kundlis/${savedRecord.id}/pdf`
    : generated
      ? `/api/kundlis/temp/${generated.temp_id}/pdf`
      : "";
  const activeFilename = savedRecord ? savedRecord.filename : generated?.suggested_filename || "Kundli.pdf";

  const handleWhatsAppShare = async () => {
    if (!generated || !activePdfUrl) return;
    setWhatsappBanner(null);
    setSharingWa(true);
    try {
      const res = await sharePdfToWhatsApp(activePdfUrl, activeFilename, generated.person_name);
      setWhatsappBanner({ method: res.method, message: res.message });
    } catch (err) {
      setWhatsappBanner({
        method: "error",
        message: err instanceof Error ? err.message : "Failed to prepare PDF for WhatsApp.",
      });
    } finally {
      setSharingWa(false);
    }
  };

  const handleBusinessApiSend = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!savedRecord) {
      setWaBizError("Please save the Kundli first before sending via WhatsApp Business API.");
      return;
    }
    setWaBizError(null);
    try {
      const res = await api.sendWhatsAppBusiness(savedRecord.id, waPhone.trim(), waConsent);
      setWaBizModalOpen(false);
      setWhatsappBanner({
        method: "whatsapp_business_cloud_api",
        message: `Sent via Meta WhatsApp Business API (Message ID: ${res.message_id || "confirmed"}).`,
      });
    } catch (err) {
      setWaBizError(err instanceof ApiError ? err.message : "WhatsApp Business API send failed.");
    }
  };

  return (
    <div className="space-y-2">
      {/* Main New Kundli Horizontal Glass Card */}
      <section className="rounded-2xl border-[1.5px] border-amber-500/85 bg-white/65 p-4 shadow-[0_14px_38px_rgba(112,20,20,0.09)] ring-1 ring-inset ring-white/75 backdrop-blur-xl sm:px-6 sm:py-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img
              src={
                orgSettings.has_logo
                  ? `/api/settings/logo?t=${encodeURIComponent(orgSettings.updated_at || "1")}`
                  : "/images/vjsp-logo.png"
              }
              alt={orgSettings.organization_name}
              className="h-10 w-10 shrink-0 rounded-full object-contain drop-shadow-xs"
            />
            <div>
              <h1 className="text-lg font-bold tracking-tight text-stone-900 sm:text-xl">New Kundli</h1>
              <p className="text-xs text-stone-500">
                {orgSettings.organization_name}
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={handleClearAllClick}
              className="inline-flex items-center gap-1.5 rounded-full border border-stone-200 bg-white px-3.5 py-1.5 text-xs font-medium text-stone-600 hover:bg-stone-50"
            >
              <RotateCcw className="h-3.5 w-3.5" />
              Clear All
            </button>
            <Link
              href="/saved"
              className="inline-flex items-center gap-1.5 rounded-full border border-amber-500/80 bg-white/75 px-4 py-1.5 text-sm font-medium text-stone-800 backdrop-blur-sm hover:bg-amber-50/90"
            >
              Saved Kundli ({totalSaved}) <ArrowRight className="h-3.5 w-3.5" />
            </Link>
          </div>
        </div>

        {formError && (
          <div role="alert" className="mt-5 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800">
            {formError}
          </div>
        )}

        <form onSubmit={validateAndGenerate} className="mt-3 space-y-3" noValidate>
          {/* Row 1: Full Name (full width) */}
          <div>
            <label htmlFor="person_name" className="block text-sm font-medium text-stone-700">
              Full name
            </label>
            <div className="relative mt-1.5">
              <User className="pointer-events-none absolute left-3.5 top-3 h-4 w-4 text-amber-700/70" />
              <input
                id="person_name"
                type="text"
                value={personName}
                onChange={(e) => setPersonName(e.target.value)}
                placeholder="Rahul Sharma"
                className="w-full rounded-xl border border-stone-200 bg-white py-2.5 pl-10 pr-4 text-sm text-stone-900 placeholder:text-stone-400 focus:border-amber-400 focus:outline-none focus:ring-2 focus:ring-amber-200"
              />
            </div>
          </div>

          {/* Row 2 (Horizontal 2-column): Gender + Birth Date */}
          <div className="grid gap-4 md:grid-cols-2">
            <div>
              <span className="block text-sm font-medium text-stone-700">Gender</span>
              <div className="mt-1.5 grid grid-cols-2 gap-3">
                <button
                  type="button"
                  onClick={() => setGender("male")}
                  className={`flex items-center justify-center gap-2 rounded-xl border py-2.5 text-sm font-medium transition ${gender === "male"
                    ? "border-amber-400 bg-amber-100/80 text-stone-900 font-semibold shadow-2xs"
                    : "border-stone-200 bg-white text-stone-700 hover:bg-stone-50"
                    }`}
                >
                  <span aria-hidden="true">♂</span> Male
                </button>
                <button
                  type="button"
                  onClick={() => setGender("female")}
                  className={`flex items-center justify-center gap-2 rounded-xl border py-2.5 text-sm font-medium transition ${gender === "female"
                    ? "border-amber-400 bg-amber-100/80 text-stone-900 font-semibold shadow-2xs"
                    : "border-stone-200 bg-white text-stone-700 hover:bg-stone-50"
                    }`}
                >
                  <span aria-hidden="true">♀</span> Female
                </button>
              </div>
            </div>

            <div>
              <label htmlFor="birth_date" className="block text-sm font-medium text-stone-700">
                Birth date <span className="text-xs font-normal text-stone-400">DD/MM/YYYY or calendar</span>
              </label>
              <div className="relative mt-1.5 flex items-center rounded-xl border border-stone-200 bg-white focus-within:border-amber-400 focus-within:ring-2 focus-within:ring-amber-200">
                <Calendar className="pointer-events-none ml-3.5 h-4 w-4 shrink-0 text-amber-700/70" />
                <input
                  id="birth_date"
                  type="text"
                  inputMode="numeric"
                  value={birthDateText}
                  onChange={(e) => {
                    const prevLen = birthDateText.length;
                    let val = e.target.value.replace(/[^\d\/.\-]/g, "");
                    // Gentle auto-slash when typing digits forward
                    if (val.length > prevLen) {
                      const digitsOnly = val.replace(/\D/g, "").slice(0, 8);
                      if (digitsOnly.length >= 5 && !val.includes("/") && !val.includes("-")) {
                        val = `${digitsOnly.slice(0, 2)}/${digitsOnly.slice(2, 4)}/${digitsOnly.slice(4)}`;
                      } else if (digitsOnly.length === 2 && val.length === 2) {
                        val = `${digitsOnly}/`;
                      } else if (digitsOnly.length === 4 && val.length === 5 && val[2] === "/") {
                        val = `${digitsOnly.slice(0, 2)}/${digitsOnly.slice(2, 4)}/`;
                      }
                    }
                    setBirthDateText(val);
                    const parsed = parseManualBirthDate(val);
                    setBirthDate(parsed || "");
                  }}
                  placeholder="DD/MM/YYYY"
                  maxLength={10}
                  className="w-full bg-transparent py-2.5 pl-2.5 pr-2 text-sm text-stone-900 placeholder:text-stone-400 focus:outline-none"
                />
                <div className="relative mr-1.5 flex shrink-0 items-center">
                  <button
                    type="button"
                    aria-label="Open calendar date picker"
                    onClick={() => {
                      const el = datePickerRef.current as (HTMLInputElement & { showPicker?: () => void }) | null;
                      if (el?.showPicker) {
                        try {
                          el.showPicker();
                        } catch {
                          el.focus();
                        }
                      } else {
                        el?.focus();
                      }
                    }}
                    className="rounded-lg border border-stone-200 bg-stone-50 px-2.5 py-1.5 text-xs font-medium text-stone-700 hover:bg-amber-50"
                  >
                    <Calendar className="h-3.5 w-3.5 text-amber-800" />
                  </button>
                  <input
                    ref={datePickerRef}
                    type="date"
                    aria-label="Calendar date picker"
                    min="1800-01-01"
                    max="2150-12-31"
                    value={birthDate}
                    onChange={(e) => {
                      const iso = e.target.value;
                      setBirthDate(iso);
                      setBirthDateText(formatIsoToDisplayDate(iso));
                    }}
                    tabIndex={-1}
                    className="absolute inset-0 h-full w-full cursor-pointer opacity-0"
                  />
                </div>
              </div>
            </div>
          </div>

          {/* Row 3 (Horizontal 2-column): Birth Time + Birth Place */}
          <div className="grid gap-4 md:grid-cols-2">
            <div>
              <div className="flex items-center justify-between gap-2">
                <label htmlFor="birth_time" className="text-sm font-medium text-stone-700">
                  Birth time <span className="text-xs font-normal text-stone-400">optional</span>
                </label>
                <select
                  aria-label="Birth time accuracy"
                  value={birthTimeStatus}
                  onChange={(e) => {
                    const next = e.target.value as BirthTimeStatus;
                    setBirthTimeStatus(next);
                    if (next === "unknown") {
                      setBirthHour12("");
                      setBirthMinute("");
                      setBirthSecond("00");
                    }
                  }}
                  className="rounded-lg border border-stone-200 bg-stone-50 px-2 py-0.5 text-xs text-stone-700"
                >
                  <option value="exact">Exact</option>
                  <option value="approximate">Approximate</option>
                  <option value="unknown">Unknown</option>
                </select>
              </div>
              <div className="mt-1.5 flex items-center gap-1.5 rounded-xl border border-stone-200 bg-white px-3 py-1.5 focus-within:border-amber-400 focus-within:ring-2 focus-within:ring-amber-200">
                <Clock className="h-4 w-4 shrink-0 text-amber-700/70" />
                <select
                  id="birth_time"
                  aria-label="Birth hour (12-hour)"
                  disabled={birthTimeStatus === "unknown"}
                  value={birthHour12}
                  onChange={(e) => {
                    setBirthHour12(e.target.value);
                    if (birthTimeStatus === "unknown") setBirthTimeStatus("exact");
                  }}
                  className="bg-transparent py-1 text-sm text-stone-900 focus:outline-none disabled:text-stone-400"
                >
                  <option value="">HH</option>
                  {HOURS_12.map((h) => (
                    <option key={h} value={h}>
                      {h}
                    </option>
                  ))}
                </select>
                <span className="text-stone-400">:</span>
                <select
                  aria-label="Birth minute"
                  disabled={birthTimeStatus === "unknown"}
                  value={birthMinute}
                  onChange={(e) => {
                    setBirthMinute(e.target.value);
                    if (birthTimeStatus === "unknown") setBirthTimeStatus("exact");
                  }}
                  className="bg-transparent py-1 text-sm text-stone-900 focus:outline-none disabled:text-stone-400"
                >
                  <option value="">MM</option>
                  {MINUTES_60.map((m) => (
                    <option key={m} value={m}>
                      {m}
                    </option>
                  ))}
                </select>
                <span className="text-stone-400">:</span>
                <select
                  aria-label="Birth second"
                  disabled={birthTimeStatus === "unknown"}
                  value={birthSecond}
                  onChange={(e) => setBirthSecond(e.target.value)}
                  className="bg-transparent py-1 text-sm text-stone-600 focus:outline-none disabled:text-stone-400"
                >
                  {MINUTES_60.map((s) => (
                    <option key={s} value={s}>
                      {s}
                    </option>
                  ))}
                </select>
                <div className="ml-auto inline-flex rounded-lg border border-stone-200 bg-stone-50 p-0.5">
                  <button
                    type="button"
                    disabled={birthTimeStatus === "unknown"}
                    onClick={() => setBirthPeriod("AM")}
                    className={`rounded-md px-2.5 py-1 text-xs font-semibold transition ${
                      birthPeriod === "AM"
                        ? "bg-amber-200 text-stone-950 shadow-2xs"
                        : "text-stone-600 hover:text-stone-900"
                    } disabled:opacity-50`}
                  >
                    AM
                  </button>
                  <button
                    type="button"
                    disabled={birthTimeStatus === "unknown"}
                    onClick={() => setBirthPeriod("PM")}
                    className={`rounded-md px-2.5 py-1 text-xs font-semibold transition ${
                      birthPeriod === "PM"
                        ? "bg-amber-200 text-stone-950 shadow-2xs"
                        : "text-stone-600 hover:text-stone-900"
                    } disabled:opacity-50`}
                  >
                    PM
                  </button>
                </div>
              </div>
              {(birthTimeStatus === "unknown" || birthTimeStatus === "approximate" || (!(birthHour12 && birthMinute) && birthDate)) && (
                <p className="mt-1 flex items-center gap-1 text-xs text-amber-800">
                  <AlertTriangle className="h-3.5 w-3.5 shrink-0" />
                  {birthTimeStatus === "approximate"
                    ? "Approximate time may shift Lagna and D9 boundaries."
                    : "Leaving birth time empty uses a 12:00 noon reference; Lagna & houses will be flagged unreliable."}
                </p>
              )}
            </div>

            <div className="relative">
              <div className="flex items-center justify-between gap-2">
                <label htmlFor="place_search" className="text-sm font-medium text-stone-700">
                  Birth place
                </label>
                {!hasSelectedLocation && (
                  <button
                    type="button"
                    onClick={() => {
                      setHasSelectedLocation(true);
                      setEditingLocationManually(true);
                    }}
                    className="text-xs font-medium text-amber-800 hover:underline"
                  >
                    Enter manually
                  </button>
                )}
              </div>
              <div className="mt-1.5 flex gap-2">
                <div className="relative flex-1">
                  <MapPin className="pointer-events-none absolute left-3.5 top-3 h-4 w-4 text-amber-700/70" />
                  <input
                    id="place_search"
                    type="text"
                    value={placeQuery}
                    onChange={(e) => setPlaceQuery(e.target.value)}
                    onKeyDown={(e) => {
                      if (e.key === "Enter") {
                        e.preventDefault();
                        handlePlaceSearch();
                      }
                    }}
                    placeholder="Start typing a city"
                    className="w-full rounded-xl border border-stone-200 bg-white py-2.5 pl-10 pr-3 text-sm text-stone-900 placeholder:text-stone-400 focus:border-amber-400 focus:outline-none focus:ring-2 focus:ring-amber-200"
                  />
                </div>
                <button
                  type="button"
                  onClick={handlePlaceSearch}
                  disabled={searchingPlace}
                  className="inline-flex items-center gap-1.5 rounded-xl border border-stone-200 bg-stone-50 px-3.5 py-2.5 text-sm font-medium text-stone-700 hover:bg-stone-100 disabled:opacity-50"
                >
                  <Search className="h-4 w-4" />
                  {searchingPlace ? "..." : "Find"}
                </button>
              </div>

              {placeWarnings.map((w, idx) => (
                <p key={idx} className="mt-1 text-xs text-amber-800">
                  {w}
                </p>
              ))}

              {placeCandidates.length > 0 && (
                <ul className="mt-1.5 max-h-48 divide-y divide-stone-100 overflow-y-auto rounded-xl border border-stone-200 bg-white shadow-md">
                  {placeCandidates.map((c, i) => (
                    <li key={`${c.display_name}-${i}`}>
                      <button
                        type="button"
                        onClick={() => selectCandidate(c)}
                        className="w-full px-3.5 py-2 text-left text-xs hover:bg-amber-50"
                      >
                        <div className="font-semibold text-stone-900">{c.display_name}</div>
                        <div className="text-stone-500">
                          {c.latitude.toFixed(4)}°, {c.longitude.toFixed(4)}° • {c.timezone} ({c.source})
                        </div>
                      </button>
                    </li>
                  ))}
                </ul>
              )}

              {hasSelectedLocation && (
                <div className="mt-2 rounded-xl border border-amber-200 bg-amber-50/50 px-3 py-2 text-xs">
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-medium text-stone-800">
                      {[selectedLocation.city, selectedLocation.state, selectedLocation.country]
                        .filter(Boolean)
                        .join(", ")}{" "}
                      • {selectedLocation.latitude}°, {selectedLocation.longitude}° ({selectedLocation.timezone})
                    </span>
                    <button
                      type="button"
                      onClick={() => setEditingLocationManually((v) => !v)}
                      className="shrink-0 font-semibold text-terracotta hover:underline"
                    >
                      {editingLocationManually ? "Done" : "Correct place"}
                    </button>
                  </div>

                  {editingLocationManually && (
                    <div className="mt-2.5 grid grid-cols-2 gap-2 border-t border-amber-200/70 pt-2.5">
                      <input
                        type="text"
                        value={selectedLocation.city}
                        onChange={(e) => setSelectedLocation({ ...selectedLocation, city: e.target.value })}
                        placeholder="City"
                        className="rounded-lg border border-stone-300 bg-white px-2.5 py-1.5 text-xs"
                      />
                      <input
                        type="text"
                        value={selectedLocation.state}
                        onChange={(e) => setSelectedLocation({ ...selectedLocation, state: e.target.value })}
                        placeholder="State"
                        className="rounded-lg border border-stone-300 bg-white px-2.5 py-1.5 text-xs"
                      />
                      <input
                        type="text"
                        value={selectedLocation.country}
                        onChange={(e) => setSelectedLocation({ ...selectedLocation, country: e.target.value })}
                        placeholder="Country"
                        className="rounded-lg border border-stone-300 bg-white px-2.5 py-1.5 text-xs"
                      />
                      <input
                        type="text"
                        value={selectedLocation.timezone}
                        onChange={(e) => setSelectedLocation({ ...selectedLocation, timezone: e.target.value })}
                        placeholder="IANA Time Zone (e.g. Asia/Kolkata)"
                        className="rounded-lg border border-stone-300 bg-white px-2.5 py-1.5 text-xs"
                      />
                      <input
                        type="number"
                        step="0.0001"
                        value={selectedLocation.latitude}
                        onChange={(e) =>
                          setSelectedLocation({ ...selectedLocation, latitude: Number(e.target.value) })
                        }
                        placeholder="Latitude"
                        className="rounded-lg border border-stone-300 bg-white px-2.5 py-1.5 text-xs"
                      />
                      <input
                        type="number"
                        step="0.0001"
                        value={selectedLocation.longitude}
                        onChange={(e) =>
                          setSelectedLocation({ ...selectedLocation, longitude: Number(e.target.value) })
                        }
                        placeholder="Longitude"
                        className="rounded-lg border border-stone-300 bg-white px-2.5 py-1.5 text-xs"
                      />
                    </div>
                  )}
                </div>
              )}
            </div>
          </div>

          {/* Row 4: Searchable Report Language dropdown — selecting one reveals Generate CTA */}
          <div ref={languageBoxRef} className="relative">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <label htmlFor="language_search" className="text-sm font-medium text-stone-700">
                Report Language
              </label>
              <span className="text-xs text-stone-500">
                {reportLanguage
                  ? `Selected: ${getLanguageDisplay(reportLanguage)}`
                  : "Type or pick a language to generate Kundli"}
              </span>
            </div>
            <div className="relative mt-1.5">
              <Languages className="pointer-events-none absolute left-3.5 top-3 h-4 w-4 text-amber-700/70" />
              <input
                id="language_search"
                type="text"
                role="combobox"
                aria-expanded={languageDropdownOpen}
                aria-controls="language_listbox"
                autoComplete="off"
                value={
                  languageDropdownOpen
                    ? languageQuery
                    : reportLanguage
                      ? getLanguageDisplay(reportLanguage)
                      : languageQuery
                }
                onFocus={() => {
                  setLanguageQuery("");
                  setLanguageDropdownOpen(true);
                }}
                onChange={(e) => {
                  setLanguageQuery(e.target.value);
                  setLanguageDropdownOpen(true);
                }}
                onKeyDown={(e) => {
                  if (e.key === "Escape") {
                    setLanguageDropdownOpen(false);
                    setLanguageQuery("");
                  } else if (e.key === "Enter") {
                    e.preventDefault();
                    const matches = filterReportLanguages(languageQuery);
                    if (matches.length >= 1) {
                      setReportLanguage(matches[0].code);
                      setLanguageQuery("");
                      setLanguageDropdownOpen(false);
                      setFormError(null);
                    }
                  }
                }}
                placeholder="Type or select language (e.g. Hindi, Marathi, Gujarati, Tamil, English)..."
                className="w-full rounded-xl border border-stone-200 bg-white/85 py-2.5 pl-10 pr-16 text-sm text-stone-900 placeholder:text-stone-400 focus:border-amber-500 focus:bg-white focus:outline-none focus:ring-2 focus:ring-amber-200"
              />
              <div className="absolute right-2 top-1/2 flex -translate-y-1/2 items-center gap-0.5">
                {(languageQuery || reportLanguage) && (
                  <button
                    type="button"
                    aria-label="Clear selected language"
                    onClick={() => {
                      setLanguageQuery("");
                      setReportLanguage(null);
                      setLanguageDropdownOpen(false);
                    }}
                    className="rounded-md p-1 text-stone-400 hover:bg-stone-100 hover:text-stone-700"
                  >
                    <X className="h-4 w-4" />
                  </button>
                )}
                <button
                  type="button"
                  aria-label="Toggle language dropdown"
                  onClick={() => {
                    setLanguageQuery("");
                    setLanguageDropdownOpen((prev) => !prev);
                  }}
                  className="rounded-md p-1 text-stone-500 hover:bg-amber-50 hover:text-stone-800"
                >
                  <ChevronDown className={`h-4 w-4 transition-transform ${languageDropdownOpen ? "rotate-180" : ""}`} />
                </button>
              </div>
            </div>

            {languageDropdownOpen && (
              <ul
                id="language_listbox"
                role="listbox"
                className="absolute z-20 mt-1.5 max-h-56 w-full divide-y divide-stone-100 overflow-y-auto rounded-xl border border-amber-500/50 bg-white/95 shadow-lg backdrop-blur-md"
              >
                {filterReportLanguages(languageQuery).map((lang) => {
                  const active = reportLanguage === lang.code;
                  return (
                    <li key={lang.code} role="option" aria-selected={active}>
                      <button
                        type="button"
                        onClick={() => {
                          setReportLanguage(lang.code);
                          setLanguageQuery("");
                          setLanguageDropdownOpen(false);
                          setFormError(null);
                        }}
                        className={`flex w-full items-center justify-between px-3.5 py-2 text-left text-xs transition ${
                          active
                            ? "bg-amber-100/90 font-semibold text-stone-950"
                            : "text-stone-700 hover:bg-amber-50/80"
                        }`}
                      >
                        <span className="font-medium text-stone-900">
                          {lang.nativeName}
                          {lang.code !== "en" && <span className="ml-1.5 text-stone-500">({lang.name})</span>}
                        </span>
                        {active && <span className="text-[11px] font-semibold text-amber-800">Selected</span>}
                      </button>
                    </li>
                  );
                })}
                {filterReportLanguages(languageQuery).length === 0 && (
                  <li className="px-3.5 py-2.5 text-xs text-stone-500">
                    No matching language found for &ldquo;{languageQuery}&rdquo;. Try Hindi, English, Marathi, Gujarati, Bengali, Tamil, Telugu, Kannada, Malayalam, Punjabi, Odia, or Sanskrit.
                  </li>
                )}
              </ul>
            )}
          </div>

          {/* Full-width Gold Primary CTA — visible only after choosing a language */}
          {reportLanguage ? (
            <button
              type="submit"
              disabled={generating}
              className="flex w-full items-center justify-center gap-2 rounded-xl bg-[#E7C648] px-6 py-3 text-sm font-semibold text-stone-950 shadow-xs transition hover:bg-[#DBB62C] disabled:opacity-60"
            >
              {generating
                ? "Calculating & Rendering PDF..."
                : `Generate Kundli (${getLanguageDisplay(reportLanguage)})`}
              <ArrowRight className="h-4 w-4" />
            </button>
          ) : (
            <p className="rounded-xl border border-dashed border-amber-500/75 bg-amber-50/55 px-4 py-2.5 text-center text-xs font-medium text-amber-950 backdrop-blur-xs">
              Please type or select a report language above to view the Generate Kundli option.
            </p>
          )}
        </form>
      </section>

      {/* Horizontal Active Calculation Profile Strip */}
      <section className="rounded-xl border border-stone-200 bg-white px-4 py-2 shadow-xs">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-stone-100 pb-1.5">
          <div className="flex items-center gap-2">
            <h2 className="text-[11px] font-semibold uppercase tracking-wider text-stone-500">
              Active Calculation Profile
            </h2>
            {orgSettings.calculation_conventions.reviewer_confirmed ? (
              <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-2 py-0.5 text-[11px] font-medium text-emerald-700">
                <CheckCircle2 className="h-3 w-3" /> Confirmed
              </span>
            ) : (
              <span className="inline-flex items-center gap-1 rounded-full bg-amber-100 px-2 py-0.5 text-[11px] font-medium text-amber-900">
                Provisional
              </span>
            )}
          </div>
          {user.role !== "user" && (
            <Link href="/settings" className="inline-flex items-center gap-1 text-[11px] font-semibold text-terracotta hover:underline">
              Configure Settings <ArrowRight className="h-3 w-3" />
            </Link>
          )}
        </div>

        <dl className="mt-1.5 grid grid-cols-2 gap-2.5 text-xs md:grid-cols-4">
          <div>
            <dt className="text-[11px] text-stone-500">Zodiac / Ayanamsha</dt>
            <dd className="font-semibold capitalize text-stone-900">
              Sidereal ({orgSettings.calculation_conventions.ayanamsha.replace("_", " ")})
            </dd>
          </div>
          <div>
            <dt className="text-[11px] text-stone-500">House System</dt>
            <dd className="font-semibold capitalize text-stone-900">
              {orgSettings.calculation_conventions.house_system.replace(/_/g, " ")}
            </dd>
          </div>
          <div>
            <dt className="text-[11px] text-stone-500">Lunar Node</dt>
            <dd className="font-semibold capitalize text-stone-900">
              {orgSettings.calculation_conventions.lunar_node}
            </dd>
          </div>
          <div>
            <dt className="text-[11px] text-stone-500">Chart Style &amp; Dasha</dt>
            <dd className="font-semibold capitalize text-stone-900">
              {orgSettings.calculation_conventions.chart_style.replace("_", " ")} • Vimshottari
            </dd>
          </div>
        </dl>

        {user.role !== "user" && (!orgSettings.calculation_conventions.reviewer_confirmed || !orgSettings.has_logo) && (
          <div className="mt-2 flex items-center gap-1.5 rounded-lg bg-amber-50 px-2.5 py-1.5 text-[11px] text-amber-900">
            <AlertCircle className="h-3.5 w-3.5 shrink-0 text-amber-700" />
            <span>
              {!orgSettings.calculation_conventions.reviewer_confirmed &&
                "Vedic calculation conventions await astrologer reviewer sign-off. "}
              {!orgSettings.has_logo && "Organization logo and contact details are not uploaded yet."}
            </span>
          </div>
        )}
      </section>

      {/* Generated PDF Preview & Actions */}
      {generated && (
        <section
          ref={previewRef}
          className="space-y-4 rounded-2xl border border-stone-200 bg-white p-6 shadow-sm"
        >
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <div className="flex flex-wrap items-center gap-2">
                <h2 className="text-lg font-bold text-stone-900">
                  Kundli Preview — {generated.person_name}
                </h2>
                <span className="rounded-full bg-amber-100 px-2.5 py-0.5 text-xs font-semibold text-amber-900">
                  {getLanguageDisplay(generated.language)}
                </span>
              </div>
              <p className="text-xs text-stone-500">
                Review the PDF before saving or sharing.
              </p>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              <a
                href={activePdfUrl}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center gap-1.5 rounded-lg border border-stone-300 bg-white px-3 py-2 text-xs font-semibold text-stone-800 hover:bg-stone-50"
              >
                <ExternalLink className="h-3.5 w-3.5" />
                View PDF
              </a>
              <a
                href={`${activePdfUrl}?download=true`}
                download={activeFilename}
                className="inline-flex items-center gap-1.5 rounded-lg border border-stone-300 bg-white px-3 py-2 text-xs font-semibold text-stone-800 hover:bg-stone-50"
              >
                <Download className="h-3.5 w-3.5" />
                Download PDF
              </a>
              {!savedRecord && (
                <button
                  type="button"
                  onClick={() => {
                    setSaveError(null);
                    setSaveDialogOpen(true);
                  }}
                  className="inline-flex items-center gap-1.5 rounded-lg bg-terracotta px-3.5 py-2 text-xs font-semibold text-white hover:bg-stone-900"
                >
                  <BookmarkPlus className="h-3.5 w-3.5" />
                  Save Kundli
                </button>
              )}
              <button
                type="button"
                disabled={sharingWa}
                onClick={handleWhatsAppShare}
                className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-700 px-3.5 py-2 text-xs font-semibold text-white hover:bg-emerald-800 disabled:opacity-60"
              >
                <Send className="h-3.5 w-3.5" />
                {sharingWa ? "Preparing..." : "Send to WhatsApp"}
              </button>
              {capabilities?.whatsapp_business_api_configured && savedRecord && (
                <button
                  type="button"
                  onClick={() => setWaBizModalOpen(true)}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-emerald-700 px-3 py-2 text-xs font-semibold text-emerald-800 hover:bg-emerald-50"
                >
                  Official WhatsApp API
                </button>
              )}
              <button
                type="button"
                onClick={() => {
                  if (generated?.temp_id && !savedRecord) {
                    api.discardTempKundli(generated.temp_id).catch(() => { });
                  }
                  setGenerated(null);
                  setSavedRecord(null);
                  setWhatsappBanner(null);
                }}
                className="inline-flex items-center gap-1.5 rounded-lg px-3 py-2 text-xs font-medium text-stone-600 hover:bg-stone-100"
              >
                <RefreshCw className="h-3.5 w-3.5" />
                Generate Again
              </button>
            </div>
          </div>

          {generated.warnings.length > 0 && (
            <div className="space-y-1 rounded-xl border border-amber-300 bg-amber-50 p-3 text-xs text-amber-950">
              {generated.warnings.map((w, i) => (
                <div key={i} className="flex items-start gap-2">
                  <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0 text-amber-700" />
                  <span>{w}</span>
                </div>
              ))}
            </div>
          )}

          {savedRecord && (
            <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-900">
              <div className="flex items-center gap-2">
                <CheckCircle2 className="h-4 w-4 text-emerald-700" />
                <span>
                  Saved as <strong>{savedRecord.saved_name}</strong> ({savedRecord.filename})
                </span>
              </div>
              <Link href="/saved" className="text-xs font-semibold text-emerald-800 underline">
                Open Saved Kundlis
              </Link>
            </div>
          )}

          {whatsappBanner && (
            <div className="rounded-xl border border-stone-200 bg-stone-50 px-4 py-3 text-xs text-stone-800">
              <span className="font-semibold uppercase tracking-wide text-stone-500">
                WhatsApp ({whatsappBanner.method.replace(/_/g, " ")}):{" "}
              </span>
              {whatsappBanner.message}
            </div>
          )}

          <div className="grid grid-cols-2 gap-3 rounded-xl border border-stone-100 bg-parchment p-3.5 text-xs sm:grid-cols-4">
            <div>
              <span className="block text-stone-500">Lagna</span>
              <span className="font-semibold text-stone-900">{generated.chart_data.ascendant_sign}</span>
            </div>
            <div>
              <span className="block text-stone-500">Moon Rashi</span>
              <span className="font-semibold text-stone-900">{generated.chart_data.moon_sign}</span>
            </div>
            <div>
              <span className="block text-stone-500">Nakshatra</span>
              <span className="font-semibold text-stone-900">
                {generated.chart_data.moon_nakshatra} (P{generated.chart_data.moon_pada})
              </span>
            </div>
            <div>
              <span className="block text-stone-500">UTC Time</span>
              <span className="font-semibold text-stone-900">
                {generated.calculation_meta.utc_datetime_iso.slice(0, 19).replace("T", " ")}
              </span>
            </div>
          </div>

          <div className="overflow-hidden rounded-xl border border-stone-200 bg-stone-100">
            <iframe
              key={activePdfUrl}
              src={activePdfUrl}
              title={`Kundli PDF preview for ${generated.person_name}`}
              className="h-[640px] w-full"
            />
          </div>
        </section>
      )}

      {/* Horizontal Recently Saved Kundlis Strip */}
      {recent.length > 0 && (
        <section className="rounded-2xl border border-stone-200 bg-white p-5 shadow-xs">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold text-stone-900">Recently Saved Kundlis</h2>
            <Link href="/saved" className="inline-flex items-center gap-1 text-xs font-semibold text-terracotta hover:underline">
              View all {totalSaved} <ArrowRight className="h-3.5 w-3.5" />
            </Link>
          </div>
          <div className="mt-3 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            {recent.map((item) => (
              <div key={item.id} className="flex flex-col justify-between rounded-xl border border-stone-100 bg-parchment p-3.5">
                <div>
                  <div className="flex items-center justify-between gap-2">
                    <p className="truncate text-sm font-semibold text-stone-900">{item.saved_name}</p>
                    <span className="shrink-0 rounded-full bg-stone-200/80 px-2 py-0.5 text-[10px] font-semibold text-stone-700">
                      {(item.language && LANGUAGE_BY_CODE[item.language]?.shortLabel) || "EN"}
                    </span>
                  </div>
                  <p className="truncate text-xs text-stone-500">
                    {item.person_name} • {item.birth_date}
                  </p>
                </div>
                <div className="mt-3 flex items-center gap-2">
                  <a
                    href={`/api/kundlis/${item.id}/pdf`}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="rounded-lg border border-stone-200 bg-white px-2.5 py-1 text-xs font-medium text-stone-700 hover:bg-stone-50"
                  >
                    Open
                  </a>
                  <a
                    href={`/api/kundlis/${item.id}/pdf?download=true`}
                    download={item.filename}
                    className="inline-flex items-center gap-1 rounded-lg bg-stone-200/70 px-2.5 py-1 text-xs font-medium text-stone-800 hover:bg-stone-200"
                  >
                    <Download className="h-3 w-3" /> PDF
                  </a>
                </div>
              </div>
            ))}
          </div>
        </section>
      )}

      {/* Confirm Clear All */}
      <ConfirmDialog
        open={clearConfirmOpen}
        title="Discard Unsaved Kundli Preview?"
        description="Clear All will reset every birth input and delete this unsaved temporary PDF preview. Previously saved Kundlis will remain intact."
        confirmLabel="Clear Form & Discard Preview"
        destructive
        onConfirm={executeClearAll}
        onCancel={() => setClearConfirmOpen(false)}
      />

      {/* Save Kundli Name Modal */}
      {saveDialogOpen && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-stone-950/50 p-4 backdrop-blur-xs"
          role="dialog"
          aria-modal="true"
        >
          <form
            onSubmit={handleSaveKundli}
            className="w-full max-w-md rounded-xl border border-stone-200 bg-white p-6 shadow-xl"
          >
            <h3 className="text-base font-semibold text-stone-900">Save Kundli</h3>
            <p className="mt-1 text-xs text-stone-500">
              Choose a display name for Saved Kundlis. The downloadable PDF filename will be sanitized automatically.
            </p>
            {saveError && <p className="mt-3 rounded-lg bg-red-50 px-3 py-2 text-xs text-red-700">{saveError}</p>}
            <div className="mt-4">
              <label htmlFor="save_name" className="block text-sm font-medium text-stone-800">
                Saved Kundli Name
              </label>
              <input
                id="save_name"
                type="text"
                value={saveNameInput}
                onChange={(e) => setSaveNameInput(e.target.value)}
                className="mt-1.5 w-full rounded-lg border border-stone-300 px-3 py-2 text-sm text-stone-900 focus:border-terracotta focus:outline-none focus:ring-2 focus:ring-amber-200"
                autoFocus
              />
            </div>
            <div className="mt-6 flex justify-end gap-2.5">
              <button
                type="button"
                onClick={() => setSaveDialogOpen(false)}
                className="rounded-lg border border-stone-300 px-4 py-2 text-sm font-medium text-stone-700 hover:bg-stone-50"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={saving}
                className="rounded-lg bg-terracotta px-4 py-2 text-sm font-semibold text-white hover:bg-stone-900 disabled:opacity-60"
              >
                {saving ? "Saving..." : "Save Kundli"}
              </button>
            </div>
          </form>
        </div>
      )}

      {/* Optional Official Meta WhatsApp Business API Modal */}
      {waBizModalOpen && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-stone-950/50 p-4"
          role="dialog"
          aria-modal="true"
        >
          <form
            onSubmit={handleBusinessApiSend}
            className="w-full max-w-md rounded-xl border border-stone-200 bg-white p-6 shadow-xl"
          >
            <h3 className="text-base font-semibold text-stone-900">Send via Official WhatsApp Business API</h3>
            {waBizError && <p className="mt-3 rounded bg-red-50 px-3 py-2 text-xs text-red-700">{waBizError}</p>}
            <div className="mt-4 space-y-3">
              <div>
                <label className="block text-xs font-medium text-stone-700">Recipient Phone (E.164)</label>
                <input
                  type="tel"
                  value={waPhone}
                  onChange={(e) => setWaPhone(e.target.value)}
                  placeholder="+919876543210"
                  className="mt-1 w-full rounded-lg border border-stone-300 px-3 py-2 text-sm"
                />
              </div>
              <label className="flex items-start gap-2 text-xs text-stone-700">
                <input
                  type="checkbox"
                  checked={waConsent}
                  onChange={(e) => setWaConsent(e.target.checked)}
                  className="mt-0.5"
                />
                <span>Recipient has explicitly consented to receive this Kundli PDF on WhatsApp.</span>
              </label>
            </div>
            <div className="mt-6 flex justify-end gap-2">
              <button
                type="button"
                onClick={() => setWaBizModalOpen(false)}
                className="rounded-lg border border-stone-300 px-4 py-2 text-sm"
              >
                Cancel
              </button>
              <button
                type="submit"
                className="rounded-lg bg-emerald-700 px-4 py-2 text-sm font-semibold text-white"
              >
                Send Document
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}

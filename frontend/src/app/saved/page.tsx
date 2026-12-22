"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import {
  Download,
  ExternalLink,
  Eye,
  FilePlus2,
  Pencil,
  Search,
  Send,
  Trash2,
  X,
} from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { ConfirmDialog } from "@/components/ConfirmDialog";
import { api, ApiError } from "@/lib/api";
import { LANGUAGE_BY_CODE } from "@/lib/languages";
import { sharePdfToWhatsApp } from "@/lib/whatsapp";
import type { SavedKundliSummary } from "@/types";

export default function SavedKundlisPage() {
  const [items, setItems] = useState<SavedKundliSummary[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const [query, setQuery] = useState("");
  const [sortBy, setSortBy] = useState("created_at");
  const [sortOrder, setSortOrder] = useState<"asc" | "desc">("desc");

  const [previewTarget, setPreviewTarget] = useState<SavedKundliSummary | null>(null);
  const [renameTarget, setRenameTarget] = useState<SavedKundliSummary | null>(null);
  const [renameInput, setRenameInput] = useState("");
  const [renaming, setRenaming] = useState(false);

  const [deleteTarget, setDeleteTarget] = useState<SavedKundliSummary | null>(null);
  const [deleting, setDeleting] = useState(false);

  const loadList = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.listKundlis({
        q: query.trim() || undefined,
        sort_by: sortBy,
        sort_order: sortOrder,
        limit: 100,
      });
      setItems(res.items);
      setTotal(res.total);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to load saved Kundlis.");
    } finally {
      setLoading(false);
    }
  }, [query, sortBy, sortOrder]);

  useEffect(() => {
    const t = setTimeout(loadList, 200);
    return () => clearTimeout(t);
  }, [loadList]);

  const handleRenameSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!renameTarget) return;
    if (!renameInput.trim()) {
      setError("Saved Kundli name cannot be empty.");
      return;
    }
    setRenaming(true);
    setError(null);
    try {
      const updated = await api.renameKundli(renameTarget.id, renameInput.trim());
      setRenameTarget(null);
      setNotice(`Renamed to "${updated.saved_name}" (${updated.filename}).`);
      await loadList();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to rename record.");
    } finally {
      setRenaming(false);
    }
  };

  const handleDeleteConfirm = async () => {
    if (!deleteTarget) return;
    setDeleting(true);
    setError(null);
    try {
      await api.deleteKundli(deleteTarget.id);
      setNotice(`Deleted "${deleteTarget.saved_name}".`);
      setDeleteTarget(null);
      await loadList();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to delete record.");
    } finally {
      setDeleting(false);
    }
  };

  const handleWhatsApp = async (item: SavedKundliSummary) => {
    setNotice(null);
    setError(null);
    try {
      const res = await sharePdfToWhatsApp(
        `/api/kundlis/${item.id}/pdf`,
        item.filename,
        item.person_name
      );
      setNotice(res.message);
    } catch (err) {
      setError(err instanceof Error ? err.message : "WhatsApp share failed.");
    }
  };

  return (
    <AppShell>
      {() => (
        <div className="space-y-6">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h1 className="text-2xl font-bold tracking-tight text-stone-900">Saved Kundlis</h1>
              <p className="text-sm text-stone-600">
                Search, sort, open, download, rename, or remove saved Kundli records ({total} total).
              </p>
            </div>
            <Link
              href="/generate"
              className="inline-flex items-center gap-2 rounded-xl bg-terracotta px-4 py-2.5 text-sm font-semibold text-white shadow-xs hover:bg-stone-900"
            >
              <FilePlus2 className="h-4 w-4" />
              Generate Kundli
            </Link>
          </div>

          {error && (
            <div role="alert" className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800">
              {error}
            </div>
          )}
          {notice && (
            <div className="flex items-center justify-between rounded-xl border border-stone-200 bg-white px-4 py-3 text-sm text-stone-800 shadow-xs">
              <span>{notice}</span>
              <button type="button" onClick={() => setNotice(null)} className="text-stone-400 hover:text-stone-700">
                <X className="h-4 w-4" />
              </button>
            </div>
          )}

          {/* Search & Sort Controls */}
          <div className="flex flex-col gap-3 rounded-2xl border border-stone-200 bg-white p-4 shadow-xs sm:flex-row sm:items-center">
            <div className="relative flex-1">
              <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-stone-400" />
              <input
                type="search"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Search by saved name, person name, reference no., or creator..."
                className="w-full rounded-lg border border-stone-300 py-2 pl-9 pr-3 text-sm text-stone-900 focus:border-terracotta focus:outline-none focus:ring-2 focus:ring-amber-200"
              />
            </div>

            <div className="flex items-center gap-2">
              <label htmlFor="sort_by" className="text-xs font-medium text-stone-500">
                Sort by
              </label>
              <select
                id="sort_by"
                value={sortBy}
                onChange={(e) => setSortBy(e.target.value)}
                className="rounded-lg border border-stone-300 bg-white px-3 py-2 text-sm text-stone-800"
              >
                <option value="created_at">Creation Date</option>
                <option value="saved_name">Saved Name</option>
                <option value="person_name">Person&apos;s Name</option>
                <option value="birth_date">Birth Date</option>
              </select>
              <select
                aria-label="Sort direction"
                value={sortOrder}
                onChange={(e) => setSortOrder(e.target.value as "asc" | "desc")}
                className="rounded-lg border border-stone-300 bg-white px-3 py-2 text-sm text-stone-800"
              >
                <option value="desc">Descending</option>
                <option value="asc">Ascending</option>
              </select>
            </div>
          </div>

          {/* Saved Records Table */}
          <div className="overflow-hidden rounded-2xl border border-stone-200 bg-white shadow-xs">
            {loading ? (
              <div className="p-8 text-center text-sm text-stone-500">Loading saved Kundlis...</div>
            ) : items.length === 0 ? (
              <div className="p-10 text-center">
                <p className="text-sm text-stone-600">
                  {query ? "No saved Kundlis match your search." : "No Kundlis have been saved yet."}
                </p>
              </div>
            ) : (
              <div className="overflow-x-auto">
                <table className="min-w-full divide-y divide-stone-200 text-left text-sm">
                  <thead className="bg-sand/70 text-xs font-semibold uppercase tracking-wider text-stone-600">
                    <tr>
                      <th className="px-4 py-3">Saved Name</th>
                      <th className="px-4 py-3">Person</th>
                      <th className="px-4 py-3">Birth Date</th>
                      <th className="px-4 py-3">Created</th>
                      <th className="px-4 py-3">Creator</th>
                      <th className="px-4 py-3 text-right">Actions</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-stone-100">
                    {items.map((item) => (
                      <tr key={item.id} className="hover:bg-parchment/70">
                        <td className="px-4 py-3.5">
                          <div className="flex items-center gap-2">
                            <span className="font-semibold text-stone-900">{item.saved_name}</span>
                            <span className="rounded-full bg-stone-100 px-2 py-0.5 text-[10px] font-semibold text-stone-700">
                              {(item.language && LANGUAGE_BY_CODE[item.language]?.shortLabel) || "EN"}
                            </span>
                          </div>
                          <div className="text-xs text-stone-500">{item.filename}</div>
                        </td>
                        <td className="px-4 py-3.5">
                          <div className="text-stone-900">{item.person_name}</div>
                          <div className="text-xs text-stone-500">{item.location_display}</div>
                        </td>
                        <td className="px-4 py-3.5 text-stone-700">{item.birth_date}</td>
                        <td className="px-4 py-3.5 text-xs text-stone-600">
                          {new Date(item.created_at).toLocaleString()}
                        </td>
                        <td className="px-4 py-3.5 text-stone-700">{item.created_by.full_name}</td>
                        <td className="px-4 py-3.5">
                          <div className="flex flex-wrap items-center justify-end gap-1.5">
                            <button
                              type="button"
                              onClick={() => setPreviewTarget(item)}
                              className="inline-flex items-center gap-1 rounded-lg border border-stone-200 bg-white px-2.5 py-1.5 text-xs font-medium text-stone-700 hover:bg-stone-50"
                            >
                              <Eye className="h-3.5 w-3.5" /> Open
                            </button>
                            <a
                              href={`/api/kundlis/${item.id}/pdf?download=true`}
                              download={item.filename}
                              className="inline-flex items-center gap-1 rounded-lg border border-stone-200 bg-white px-2.5 py-1.5 text-xs font-medium text-stone-700 hover:bg-stone-50"
                            >
                              <Download className="h-3.5 w-3.5" /> Download
                            </a>
                            <button
                              type="button"
                              onClick={() => handleWhatsApp(item)}
                              className="inline-flex items-center gap-1 rounded-lg border border-emerald-200 bg-emerald-50 px-2.5 py-1.5 text-xs font-medium text-emerald-800 hover:bg-emerald-100"
                            >
                              <Send className="h-3.5 w-3.5" /> WhatsApp
                            </button>
                            <button
                              type="button"
                              onClick={() => {
                                setRenameTarget(item);
                                setRenameInput(item.saved_name);
                              }}
                              className="inline-flex items-center gap-1 rounded-lg border border-stone-200 bg-white px-2.5 py-1.5 text-xs font-medium text-stone-700 hover:bg-stone-50"
                            >
                              <Pencil className="h-3.5 w-3.5" /> Rename
                            </button>
                            <button
                              type="button"
                              onClick={() => setDeleteTarget(item)}
                              className="inline-flex items-center gap-1 rounded-lg border border-red-200 bg-red-50 px-2.5 py-1.5 text-xs font-medium text-red-700 hover:bg-red-100"
                            >
                              <Trash2 className="h-3.5 w-3.5" /> Delete
                            </button>
                          </div>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>

          {/* Embedded PDF Viewer Modal */}
          {previewTarget && (
            <div
              className="fixed inset-0 z-50 flex items-center justify-center bg-stone-950/60 p-4 backdrop-blur-xs"
              role="dialog"
              aria-modal="true"
            >
              <div className="flex h-[88vh] w-full max-w-5xl flex-col overflow-hidden rounded-2xl border border-stone-200 bg-white shadow-2xl">
                <div className="flex flex-wrap items-center justify-between gap-2 border-b border-stone-200 px-5 py-3">
                  <div>
                    <h3 className="text-sm font-semibold text-stone-900">{previewTarget.saved_name}</h3>
                    <p className="text-xs text-stone-500">{previewTarget.filename}</p>
                  </div>
                  <div className="flex items-center gap-2">
                    <a
                      href={`/api/kundlis/${previewTarget.id}/pdf`}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="inline-flex items-center gap-1 rounded-lg border border-stone-300 px-3 py-1.5 text-xs font-medium text-stone-700 hover:bg-stone-50"
                    >
                      <ExternalLink className="h-3.5 w-3.5" /> New Tab
                    </a>
                    <a
                      href={`/api/kundlis/${previewTarget.id}/pdf?download=true`}
                      download={previewTarget.filename}
                      className="inline-flex items-center gap-1 rounded-lg bg-terracotta px-3 py-1.5 text-xs font-semibold text-white hover:bg-stone-900"
                    >
                      <Download className="h-3.5 w-3.5" /> Download
                    </a>
                    <button
                      type="button"
                      onClick={() => setPreviewTarget(null)}
                      className="rounded-lg p-1.5 text-stone-500 hover:bg-stone-100"
                      aria-label="Close preview"
                    >
                      <X className="h-4 w-4" />
                    </button>
                  </div>
                </div>
                <iframe
                  src={`/api/kundlis/${previewTarget.id}/pdf`}
                  title={previewTarget.saved_name}
                  className="flex-1 bg-stone-100"
                />
              </div>
            </div>
          )}

          {/* Rename Modal */}
          {renameTarget && (
            <div
              className="fixed inset-0 z-50 flex items-center justify-center bg-stone-950/50 p-4 backdrop-blur-xs"
              role="dialog"
              aria-modal="true"
            >
              <form
                onSubmit={handleRenameSubmit}
                className="w-full max-w-md rounded-xl border border-stone-200 bg-white p-6 shadow-xl"
              >
                <h3 className="text-base font-semibold text-stone-900">Rename Saved Kundli</h3>
                <p className="mt-1 text-xs text-stone-500">
                  Both the display name and sanitized PDF filename will be updated.
                </p>
                <div className="mt-4">
                  <label htmlFor="rename_input" className="block text-sm font-medium text-stone-800">
                    New Saved Name
                  </label>
                  <input
                    id="rename_input"
                    type="text"
                    value={renameInput}
                    onChange={(e) => setRenameInput(e.target.value)}
                    className="mt-1.5 w-full rounded-lg border border-stone-300 px-3 py-2 text-sm text-stone-900 focus:border-terracotta focus:outline-none focus:ring-2 focus:ring-amber-200"
                    autoFocus
                  />
                </div>
                <div className="mt-6 flex justify-end gap-2.5">
                  <button
                    type="button"
                    onClick={() => setRenameTarget(null)}
                    className="rounded-lg border border-stone-300 px-4 py-2 text-sm font-medium text-stone-700 hover:bg-stone-50"
                  >
                    Cancel
                  </button>
                  <button
                    type="submit"
                    disabled={renaming}
                    className="rounded-lg bg-terracotta px-4 py-2 text-sm font-semibold text-white hover:bg-stone-900 disabled:opacity-60"
                  >
                    {renaming ? "Saving..." : "Save Name"}
                  </button>
                </div>
              </form>
            </div>
          )}

          {/* Delete Confirmation Modal */}
          <ConfirmDialog
            open={Boolean(deleteTarget)}
            title="Delete Saved Kundli?"
            description={
              deleteTarget
                ? `Are you sure you want to permanently delete "${deleteTarget.saved_name}" (${deleteTarget.filename})? This action cannot be undone.`
                : ""
            }
            confirmLabel="Delete Permanently"
            destructive
            busy={deleting}
            onConfirm={handleDeleteConfirm}
            onCancel={() => setDeleteTarget(null)}
          />
        </div>
      )}
    </AppShell>
  );
}

"use client";

import { load } from "@cashfreepayments/cashfree-js";

export type CashfreeMode = "sandbox" | "production";

let cachedMode: CashfreeMode | null = null;
let cachedInstancePromise: ReturnType<typeof load> | null = null;
let checkoutInFlight = false;

export async function openCashfreeCheckout(params: {
  paymentSessionId: string;
  mode: CashfreeMode;
  redirectTarget?: "_self" | "_blank" | "_modal";
}): Promise<void> {
  if (checkoutInFlight) {
    return;
  }
  const normalizedMode: CashfreeMode = params.mode === "production" ? "production" : "sandbox";
  checkoutInFlight = true;
  try {
    if (!cachedInstancePromise || cachedMode !== normalizedMode) {
      cachedMode = normalizedMode;
      cachedInstancePromise = load({ mode: normalizedMode });
    }
    const cashfree = await cachedInstancePromise;
    if (!cashfree) {
      cachedInstancePromise = null;
      throw new Error("Unable to initialize Cashfree checkout SDK.");
    }
    const result = await cashfree.checkout({
      paymentSessionId: params.paymentSessionId,
      redirectTarget: params.redirectTarget || "_self",
    });
    if (result && "error" in result && result.error) {
      throw new Error(result.error.message || "Cashfree checkout could not be opened.");
    }
  } catch (err) {
    cachedInstancePromise = null;
    throw err;
  } finally {
    checkoutInFlight = false;
  }
}

export function normalizeIndianPhoneInput(raw: string): string | null {
  const digits = raw.replace(/\D+/g, "");
  const clean =
    digits.length === 12 && digits.startsWith("91")
      ? digits.slice(2)
      : digits.length === 11 && digits.startsWith("0")
        ? digits.slice(1)
        : digits;
  return /^[6-9]\d{9}$/.test(clean) ? clean : null;
}

export function getOrCreateCheckoutRequestId(key: string): string {
  if (typeof window === "undefined") {
    return `req_${Date.now()}_${Math.random().toString(16).slice(2, 10)}`;
  }
  const storageKey = `kundli_cf_req_${key}`;
  const existing = window.sessionStorage.getItem(storageKey);
  if (existing && existing.length >= 8) {
    return existing;
  }
  const next =
    typeof crypto !== "undefined" && typeof crypto.randomUUID === "function"
      ? crypto.randomUUID()
      : `req_${Date.now()}_${Math.random().toString(16).slice(2, 10)}`;
  window.sessionStorage.setItem(storageKey, next);
  return next;
}

export function clearCheckoutRequestId(key: string): void {
  if (typeof window !== "undefined") {
    window.sessionStorage.removeItem(`kundli_cf_req_${key}`);
  }
}

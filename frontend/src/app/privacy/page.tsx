"use client";

import Link from "next/link";
import { ArrowLeft, ShieldCheck } from "lucide-react";

import { PolicyShell } from "@/components/PolicyShell";

const PRIVACY_GUARANTEES = [
  {
    number: "1",
    title: "Personal Data Protection",
    description:
      "Personal information, including full name, gender, birth date, birth time, and birthplace, is collected for authorized Kundli generation, astrological calculations, and record management.",
  },
  {
    number: "2",
    title: "Secure & Authorized Access",
    description:
      "Access to the Kundli Generation & Archive Portal is restricted to authorized administrators and staff members. Sessions automatically expire after inactivity to help prevent unauthorized access.",
  },
  {
    number: "3",
    title: "Confidential Kundli Records",
    description:
      "Generated Kundli charts, birth details, planetary calculations, and archived records must be treated as confidential and must not be shared with unauthorized individuals.",
  },
  {
    number: "4",
    title: "No Commercial Use of Personal Data",
    description:
      "Personal information collected for Kundli generation must not be sold or used for unauthorized advertising, commercial profiling, or marketing purposes.",
  },
  {
    number: "5",
    title: "Controlled Data Management",
    description:
      "Authorized administrators can manage, update, and delete Kundli records in accordance with organizational policies, applicable permissions, and legal data retention requirements.",
  },
  {
    number: "6",
    title: "No Public Registration",
    description:
      "The portal is designed exclusively for authorized staff and administrators. Individuals receiving Kundli services are not required to create personal accounts or provide login credentials.",
  },
  {
    number: "7",
    title: "Responsible Astrological Data Processing",
    description:
      "Birth information is processed for Vedic astrology calculations, Kundli generation, planetary positioning, Dasha analysis, and related astrological services.",
  },
  {
    number: "8",
    title: "Privacy & Confidentiality Commitment",
    description:
      "Vedic Marg is committed to protecting personal information and maintaining the privacy, confidentiality, and responsible management of Kundli records.",
  },
];

export default function PrivacyPage() {
  return (
    <PolicyShell>
      {({ backHref, backLabel }) => (
        <div className="w-full space-y-2.5">
          <div className="flex items-center">
            <Link
              href={backHref}
              className="inline-flex items-center gap-2 rounded-lg border border-[#E5B95C]/60 bg-white px-3.5 py-1.5 text-xs font-semibold text-[#5F1218] shadow-sm transition hover:border-[#C58F28] hover:bg-[#FAF8F4]"
            >
              <ArrowLeft className="h-3.5 w-3.5" />
              {backLabel}
            </Link>
          </div>

          <article className="overflow-hidden rounded-2xl border border-[#E5B95C]/50 bg-white shadow-sm">
            <header className="border-b border-[#E5B95C]/40 bg-gradient-to-r from-[#5F1218] via-[#4D0D12] to-[#5F1218] px-5 py-4 text-white sm:px-6">
              <div className="flex items-start gap-3">
                <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl border border-[#E5B95C]/50 bg-[#430A0E] text-[#F3D37A]">
                  <ShieldCheck className="h-5 w-5" />
                </div>
                <div className="space-y-1">
                  <h1 className="font-serif text-xl font-bold tracking-tight text-[#F3D37A] sm:text-2xl">
                    Privacy Policy
                  </h1>
                  <p className="text-sm leading-relaxed text-amber-100/90">
                    Transparent guidelines on how Vedic Marg protects personal information,
                    maintains the confidentiality of birth details, manages Kundli records, and
                    safeguards authorized staff access.
                  </p>
                </div>
              </div>
            </header>

            <div className="px-5 py-4 sm:px-6">
              <h2 className="mb-3 border-b border-[#E5B95C]/35 pb-2 text-xs font-bold tracking-wider text-[#7C2D12] uppercase sm:text-sm">
                Key Guarantees at a Glance
              </h2>

              <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
                {PRIVACY_GUARANTEES.map((item) => (
                  <section
                    key={item.number}
                    className="rounded-xl border border-[#E5B95C]/35 bg-[#FAF8F4]/55 p-4 transition hover:border-[#E5B95C]/70"
                  >
                    <h3 className="flex items-baseline gap-2.5 text-sm font-bold text-[#5F1218] sm:text-base">
                      <span className="inline-flex h-6 min-w-6 items-center justify-center rounded-md bg-white px-1.5 text-xs font-bold text-[#7C2D12] ring-1 ring-[#E5B95C]/60">
                        {item.number}
                      </span>
                      <span>{item.title}</span>
                    </h3>
                    <p className="mt-2 pl-8 text-sm leading-relaxed text-stone-700">
                      {item.description}
                    </p>
                  </section>
                ))}
              </div>
            </div>

            <footer className="border-t border-[#E5B95C]/40 bg-[#FAF8F4] px-5 py-3 text-center text-xs font-medium text-stone-600 sm:px-6">
              &copy; 2026 Vedic Marg. All Rights Reserved.
            </footer>
          </article>
        </div>
      )}
    </PolicyShell>
  );
}

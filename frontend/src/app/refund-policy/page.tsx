"use client";

import Link from "next/link";
import { ArrowLeft, Mail, MapPin, Phone, ReceiptText } from "lucide-react";

import { AppShell } from "@/components/AppShell";

const POLICY_HIGHLIGHTS = [
  {
    title: "Digital Service Activation",
    description:
      "Access to purchased Kundli generation, astrological reports, and related digital services may be provided immediately upon payment confirmation or service activation.",
  },
  {
    title: "Refund Eligibility",
    description:
      "Payments for completed Kundli generation and delivered astrological services are generally non-refundable, except where required by applicable law or agreed in writing.",
  },
  {
    title: "Service Cancellation",
    description:
      "Cancellation requests may be considered before the requested service has been initiated, processed, or delivered, subject to the applicable service terms.",
  },
];

const POLICY_SECTIONS = [
  {
    number: "1",
    title: "Overview",
    paragraphs: [
      "Thank you for using Vedic Marg.",
      "The Kundli Generation & Archive Portal provides digital Kundli generation, birth chart calculations, planetary position analysis, Dasha calculations, record management, and related Vedic astrology services.",
      "As these services involve digital processing and personalized astrological calculations based on individual birth information, the following refund and cancellation terms apply wherever paid services are offered.",
    ],
  },
  {
    number: "2",
    title: "No Refund Policy",
    paragraphs: [
      "Unless otherwise required by applicable law or expressly agreed in writing, payments for successfully completed and delivered Kundli generation and astrological services are generally final and non-refundable.",
      "Once a purchased service has been completed or the requested Kundli report has been generated and delivered, refunds will generally not be provided for:",
    ],
    bullets: [
      "Incorrect birth details submitted by the individual.",
      "Changes in personal requirements or preferences.",
      "Cancellation after successful service completion.",
      "Failure to download or access an available Kundli report.",
      "Dissatisfaction with astrological predictions or interpretations.",
      "Differences in astrological opinions or interpretations.",
      "Failure to use purchased or delivered digital services.",
    ],
    afterBullets: [
      "This policy does not restrict any refund rights available under applicable consumer protection laws.",
    ],
  },
  {
    number: "3",
    title: "Cancellation Policy",
    paragraphs: [
      "Individuals or authorized staff may submit cancellation requests before the requested paid service has been initiated or completed.",
    ],
    bullets: [
      "Cancellation requests are subject to the current processing status of the service.",
      "Cancellation after successful Kundli generation does not automatically entitle the individual to a refund.",
      "Requests involving customized astrological reports or personalized services may be governed by separately agreed terms.",
      "Where a separate written service agreement exists, its applicable terms will prevail, subject to applicable law.",
    ],
  },
  {
    number: "4",
    title: "Exceptional Refund Cases",
    paragraphs: [
      "Refund requests may be reviewed under the following circumstances:",
    ],
    bullets: [
      "Duplicate payments for the same service.",
      "Incorrect payment deductions.",
      "Payment completed but the purchased service was not delivered.",
      "Technical errors preventing successful Kundli generation.",
      "Cancellation of a paid service by the organization.",
      "Other circumstances where a refund is required by applicable law.",
    ],
    afterBullets: [
      "Refund eligibility will be determined after verification of the payment details, service records, and applicable terms.",
    ],
  },
  {
    number: "5",
    title: "Refund Processing",
    paragraphs: [
      "If a refund request is approved, the refund will generally be processed through the original payment method or another agreed payment method.",
      "Processing times may vary depending on the payment provider, banking institution, and applicable organizational procedures.",
      "Individuals may be required to provide relevant transaction details and payment confirmation for verification.",
    ],
  },
  {
    number: "6",
    title: "Free Services & Internal Portal Access",
    paragraphs: [
      "This Refund & Cancellation Policy applies only to paid services, where offered.",
      "Free Kundli generation services, internal administrative access, and non-paid portal features are not subject to monetary refunds.",
      "Authorized staff account activation or deactivation does not constitute a financial transaction.",
    ],
  },
];

export default function RefundPolicyPage() {
  return (
    <AppShell>
      {() => (
        <div className="w-full space-y-2.5">
          <div className="flex items-center">
            <Link
              href="/dashboard"
              className="inline-flex items-center gap-2 rounded-lg border border-[#E5B95C]/60 bg-white px-3.5 py-1.5 text-xs font-semibold text-[#5F1218] shadow-sm transition hover:border-[#C58F28] hover:bg-[#FAF8F4]"
            >
              <ArrowLeft className="h-3.5 w-3.5" />
              Back to Dashboard
            </Link>
          </div>

          <article className="overflow-hidden rounded-2xl border border-[#E5B95C]/50 bg-white shadow-sm">
            <header className="border-b border-[#E5B95C]/40 bg-gradient-to-r from-[#5F1218] via-[#4D0D12] to-[#5F1218] px-5 py-4 text-white sm:px-6">
              <div className="flex items-start gap-3">
                <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl border border-[#E5B95C]/50 bg-[#430A0E] text-[#F3D37A]">
                  <ReceiptText className="h-5 w-5" />
                </div>
                <div className="space-y-1">
                  <h1 className="font-serif text-xl font-bold tracking-tight text-[#F3D37A] sm:text-2xl">
                    Refund &amp; Cancellation Policy
                  </h1>
                  <p className="text-sm leading-relaxed text-amber-100/90">
                    Standard terms governing Kundli generation, astrological services, digital
                    service activation, cancellations, and refund eligibility for Vedic Marg.
                  </p>
                </div>
              </div>
            </header>

            <div className="space-y-4 px-5 py-4 sm:px-6">
              <div className="rounded-xl border border-[#E5B95C]/40 bg-[#FAF8F4] p-4 text-xs leading-relaxed text-stone-700 sm:text-sm">
                <div className="flex flex-wrap gap-x-6 gap-y-1 font-medium">
                  <span>
                    <strong className="text-[#5F1218]">Organization:</strong> Vedic Marg
                  </span>
                  <span>
                    <strong className="text-[#5F1218]">Location:</strong> Prayagraj, Uttar Pradesh,
                    India
                  </span>
                </div>
                <p className="mt-1.5 text-stone-600">
                  We encourage individuals to clarify the applicable service charges, cancellation
                  terms, and refund eligibility before purchasing any paid astrological service.
                </p>
              </div>

              <div>
                <h2 className="mb-3 border-b border-[#E5B95C]/35 pb-2 text-xs font-bold tracking-wider text-[#7C2D12] uppercase sm:text-sm">
                  Key Policy Highlights
                </h2>
                <div className="grid grid-cols-1 gap-3 md:grid-cols-3">
                  {POLICY_HIGHLIGHTS.map((item) => (
                    <div
                      key={item.title}
                      className="rounded-xl border border-[#E5B95C]/35 bg-[#FAF8F4]/55 p-4"
                    >
                      <h3 className="text-sm font-bold text-[#5F1218]">{item.title}</h3>
                      <p className="mt-1.5 text-xs leading-relaxed text-stone-700 sm:text-sm">
                        {item.description}
                      </p>
                    </div>
                  ))}
                </div>
              </div>

              <div className="divide-y divide-[#E5B95C]/25">
                {POLICY_SECTIONS.map((section) => (
                  <section key={section.number} className="py-3.5 first:pt-1">
                    <h2 className="flex items-baseline gap-2.5 text-base font-bold text-[#5F1218] sm:text-lg">
                      <span className="inline-flex h-6 min-w-6 items-center justify-center rounded-md bg-[#FAF8F4] px-1.5 text-xs font-bold text-[#7C2D12] ring-1 ring-[#E5B95C]/60">
                        {section.number}
                      </span>
                      <span>{section.title}</span>
                    </h2>

                    <div className="mt-2 space-y-2 pl-8 text-sm leading-relaxed text-stone-700">
                      {section.paragraphs.map((paragraph, index) => (
                        <p key={index}>{paragraph}</p>
                      ))}

                      {section.bullets && (
                        <ul className="list-disc space-y-1 pl-5 marker:text-[#B45309]">
                          {section.bullets.map((bullet, index) => (
                            <li key={index}>{bullet}</li>
                          ))}
                        </ul>
                      )}

                      {section.afterBullets?.map((paragraph, index) => (
                        <p key={`after-${index}`}>{paragraph}</p>
                      ))}
                    </div>
                  </section>
                ))}

                <section className="pt-3.5 pb-1">
                  <h2 className="flex items-baseline gap-2.5 text-base font-bold text-[#5F1218] sm:text-lg">
                    <span className="inline-flex h-6 min-w-6 items-center justify-center rounded-md bg-[#FAF8F4] px-1.5 text-xs font-bold text-[#7C2D12] ring-1 ring-[#E5B95C]/60">
                      7
                    </span>
                    <span>Contact Us</span>
                  </h2>

                  <div className="mt-2 space-y-3 pl-8 text-sm leading-relaxed text-stone-700">
                    <p>
                      If you have any questions regarding this Refund &amp; Cancellation Policy,
                      service cancellation, payments, or applicable refund terms, please contact
                      Fourise Software Solutions Pvt. Ltd. through the official support channels
                      provided below.
                    </p>

                    <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
                      <a
                        href="tel:+919527605805"
                        className="flex items-start gap-2.5 rounded-xl border border-[#E5B95C]/40 bg-[#FAF8F4] p-3 transition hover:border-[#C58F28]"
                      >
                        <Phone className="mt-0.5 h-4 w-4 shrink-0 text-[#7C2D12]" />
                        <div>
                          <div className="text-xs font-bold text-[#5F1218]">Phone</div>
                          <div className="text-xs text-stone-700 sm:text-sm">+91 95276 05805</div>
                        </div>
                      </a>

                      <a
                        href="mailto:info@fouriseindia.com"
                        className="flex items-start gap-2.5 rounded-xl border border-[#E5B95C]/40 bg-[#FAF8F4] p-3 transition hover:border-[#C58F28]"
                      >
                        <Mail className="mt-0.5 h-4 w-4 shrink-0 text-[#7C2D12]" />
                        <div>
                          <div className="text-xs font-bold text-[#5F1218]">Email</div>
                          <div className="text-xs text-stone-700 sm:text-sm">
                            info@fouriseindia.com
                          </div>
                        </div>
                      </a>

                      <div className="flex items-start gap-2.5 rounded-xl border border-[#E5B95C]/40 bg-[#FAF8F4] p-3">
                        <MapPin className="mt-0.5 h-4 w-4 shrink-0 text-[#7C2D12]" />
                        <div>
                          <div className="text-xs font-bold text-[#5F1218]">Location</div>
                          <div className="text-xs text-stone-700 sm:text-sm">
                            305, City Vista, Kharadi, Pune 411014
                          </div>
                        </div>
                      </div>
                    </div>

                    <p>
                      We will be happy to clarify the applicable terms before you purchase or
                      subscribe to any Vedic Marg Kundli or astrological service.
                    </p>
                  </div>
                </section>
              </div>
            </div>

            <footer className="border-t border-[#E5B95C]/40 bg-[#FAF8F4] px-5 py-3 text-center text-xs font-medium text-stone-600 sm:px-6">
              &copy; 2026 Vedic Marg. All Rights Reserved.
            </footer>
          </article>
        </div>
      )}
    </AppShell>
  );
}

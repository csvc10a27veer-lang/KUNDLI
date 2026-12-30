"use client";

import Link from "next/link";
import { ArrowLeft, ScrollText } from "lucide-react";

import { PolicyShell } from "@/components/PolicyShell";

const TERMS_SECTIONS = [
  {
    number: "1",
    title: "Agreement to Terms",
    paragraphs: [
      "By accessing or using the Vedic Marg Kundli Generation & Archive Portal, whether as an administrator or an authorized staff member, you agree to be bound by these Terms and Conditions.",
      "This platform is designed for generating, managing, storing, and accessing Kundli records and Vedic astrology calculations. If you do not agree to these terms, you may not access or use the platform.",
    ],
  },
  {
    number: "2",
    title: "User Accounts & Responsibilities",
    paragraphs: [
      "Access to the platform is restricted to authorized administrators and staff members.",
    ],
    bullets: [
      "Users must provide accurate and current account information.",
      "Users are responsible for safeguarding their login credentials and all activities performed under their accounts.",
      "Sharing login credentials or allowing unauthorized individuals to access the portal is strictly prohibited.",
      "Any unauthorized access or security breach must be reported immediately to the portal administrator.",
      "Sessions automatically expire after a period of inactivity to maintain security.",
      "Account creation, modification, and deactivation are managed by authorized administrators.",
    ],
  },
  {
    number: "3",
    title: "Kundli Generation & Accuracy",
    paragraphs: [
      "The platform generates Kundli charts and astrological calculations based on the birth details provided by users, including name, gender, birth date, birth time, and birthplace.",
    ],
    bullets: [
      "Users are responsible for entering accurate birth information.",
      "Incorrect or incomplete information may result in inaccurate astrological calculations.",
      "Kundli calculations are based on the configured Vedic astrology calculation profile, including Ayanamsha, planetary positions, house systems, and Dasha calculations.",
      "Generated Kundli charts should be reviewed by a qualified astrologer before professional interpretation.",
      "Astrological predictions and interpretations are not guaranteed outcomes.",
    ],
  },
  {
    number: "4",
    title: "Acceptable Use of the Platform",
    paragraphs: [
      "Users must use the platform responsibly and exclusively for authorized purposes.",
      "The following activities are strictly prohibited:",
    ],
    bullets: [
      "Entering false, misleading, or unauthorized personal information.",
      "Accessing, modifying, or deleting Kundli records without permission.",
      "Sharing confidential Kundli records with unauthorized individuals.",
      "Using the platform for fraudulent, unlawful, or misleading activities.",
      "Attempting to bypass authentication or exploit system vulnerabilities.",
      "Uploading malicious content, scripts, or software that may compromise platform security.",
    ],
  },
  {
    number: "5",
    title: "Data Privacy & Confidentiality",
    paragraphs: [
      "The platform processes personal information required for Kundli generation and record management.",
    ],
    bullets: [
      "Personal details and Kundli records must be treated as confidential.",
      "Users must obtain appropriate consent before collecting or entering another individual's birth information.",
      "Kundli records must not be disclosed, distributed, or used for unauthorized purposes.",
      "Access to stored records is restricted according to authorized user permissions.",
      "Personal information must be handled in accordance with applicable data protection laws and the platform's Privacy Policy.",
    ],
  },
  {
    number: "6",
    title: "Kundli Records & Archive Management",
    paragraphs: [
      "The platform allows authorized users to generate, save, retrieve, and manage Kundli records.",
    ],
    bullets: [
      "Saved Kundli records may be accessed for legitimate institutional and astrological purposes.",
      "Users must verify information before saving or updating records.",
      "Unauthorized modification, duplication, or deletion of archived records is prohibited.",
      "Administrators may manage, restrict, or remove records in accordance with organizational policies and applicable legal requirements.",
      "Users are responsible for maintaining the accuracy and confidentiality of archived information.",
    ],
  },
  {
    number: "7",
    title: "Intellectual Property Rights",
    paragraphs: [
      "The Vedic Marg portal, including its user interface, logos, branding, software code, chart designs, calculation implementations, and proprietary features, is protected by applicable intellectual property laws.",
      "Users may not:",
    ],
    bullets: [
      "Copy, reproduce, or distribute proprietary platform materials without authorization.",
      "Reverse engineer, decompile, or modify the software without permission, except where permitted by law.",
      "Use the organization's name, logos, or branding for unauthorized commercial purposes.",
      "Claim ownership of proprietary platform features or software.",
    ],
  },
  {
    number: "8",
    title: "Disclaimer of Astrological Services",
    paragraphs: [
      "The Kundli charts, planetary calculations, Dasha information, and astrological interpretations generated through this platform are based on traditional Vedic astrology principles.",
      "The information is intended for astrological, educational, and informational purposes only.",
      "Astrological information should not be considered a substitute for professional medical, legal, financial, psychological, or other expert advice.",
      "Vedic Marg does not guarantee the accuracy of predictions or specific future outcomes based on generated Kundli charts.",
    ],
  },
  {
    number: "9",
    title: "System Availability & Limitation of Liability",
    paragraphs: [
      "The platform is provided on an \"as is\" and \"as available\" basis.",
      "While reasonable efforts are made to maintain system accuracy, security, and availability, uninterrupted access cannot be guaranteed.",
      "To the extent permitted by applicable law, Vedic Marg shall not be liable for losses or damages arising from:",
    ],
    bullets: [
      "Incorrect birth details entered by users.",
      "Misinterpretation of astrological calculations or predictions.",
      "Internet connectivity issues or third-party service interruptions.",
      "Temporary system maintenance or technical failures.",
      "Unauthorized use resulting from compromised user credentials.",
      "Decisions made solely on the basis of astrological information.",
    ],
  },
  {
    number: "10",
    title: "Account Suspension & Termination",
    paragraphs: [
      "The portal administrator reserves the right to restrict, suspend, or terminate user access in cases of:",
    ],
    bullets: [
      "Violation of these Terms and Conditions.",
      "Unauthorized access or misuse of confidential information.",
      "Security threats or suspicious activities.",
      "Misuse of Kundli generation and archive management features.",
      "Termination of employment or institutional authorization.",
    ],
  },
  {
    number: "11",
    title: "Governing Law",
    paragraphs: [
      "These Terms and Conditions shall be governed by and interpreted in accordance with the applicable laws of India.",
    ],
  },
  {
    number: "12",
    title: "Changes to Terms & Conditions",
    paragraphs: [
      "Vedic Marg reserves the right to update or modify these Terms and Conditions when necessary.",
      "Any changes will be reflected on this page along with the revised update date. Continued use of the platform after such changes constitutes acceptance of the revised terms, subject to applicable law.",
    ],
  },
  {
    number: "13",
    title: "Contact & Support",
    paragraphs: [
      "For questions regarding these Terms and Conditions, account access, Kundli records, privacy, or technical assistance, please contact your authorized portal administrator.",
    ],
  },
];

export default function TermsPage() {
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
                  <ScrollText className="h-5 w-5" />
                </div>
                <div className="space-y-1">
                  <h1 className="font-serif text-xl font-bold tracking-tight text-[#F3D37A] sm:text-2xl">
                    Terms &amp; Conditions
                  </h1>
                  <p className="text-sm leading-relaxed text-amber-100/90">
                    Rules, rights, and responsibilities for administrators and authorized staff
                    using the Vedic Marg Kundli Generation &amp; Archive Portal.
                  </p>
                </div>
              </div>
            </header>

            <div className="divide-y divide-[#E5B95C]/25 px-5 py-2 sm:px-6">
              {TERMS_SECTIONS.map((section) => (
                <section key={section.number} className="py-3.5 first:pt-2.5 last:pb-2.5">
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
                  </div>
                </section>
              ))}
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

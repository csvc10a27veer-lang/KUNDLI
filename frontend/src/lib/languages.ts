import type { ReportLanguage } from "@/types";

export interface ReportLanguageOption {
  code: ReportLanguage;
  name: string;
  nativeName: string;
  shortLabel: string;
  aliases: string[];
}

export const REPORT_LANGUAGES: ReportLanguageOption[] = [
  { code: "hi", name: "Hindi", nativeName: "हिन्दी", shortLabel: "हिन्दी", aliases: ["hindi", "hin", "devanagari"] },
  { code: "en", name: "English", nativeName: "English", shortLabel: "EN", aliases: ["english", "eng"] },
  { code: "mr", name: "Marathi", nativeName: "मराठी", shortLabel: "मराठी", aliases: ["marathi", "mar"] },
  { code: "gu", name: "Gujarati", nativeName: "ગુજરાતી", shortLabel: "ગુજરાતી", aliases: ["gujarati", "guj"] },
  { code: "bn", name: "Bengali", nativeName: "বাংলা", shortLabel: "বাংলা", aliases: ["bengali", "bangla", "ben", "bn"] },
  { code: "ta", name: "Tamil", nativeName: "தமிழ்", shortLabel: "தமிழ்", aliases: ["tamil", "tam"] },
  { code: "te", name: "Telugu", nativeName: "తెలుగు", shortLabel: "తెలుగు", aliases: ["telugu", "tel"] },
  { code: "kn", name: "Kannada", nativeName: "ಕನ್ನಡ", shortLabel: "ಕನ್ನಡ", aliases: ["kannada", "kan"] },
  { code: "ml", name: "Malayalam", nativeName: "മലയാളം", shortLabel: "മലയാളം", aliases: ["malayalam", "mal"] },
  { code: "pa", name: "Punjabi", nativeName: "ਪੰਜਾਬੀ", shortLabel: "ਪੰਜਾਬੀ", aliases: ["punjabi", "panjabi", "gurmukhi", "pun"] },
  { code: "or", name: "Odia", nativeName: "ଓଡ଼ିଆ", shortLabel: "ଓଡ଼ିଆ", aliases: ["odia", "oriya", "ori"] },
  { code: "sa", name: "Sanskrit", nativeName: "संस्कृतम्", shortLabel: "संस्कृत", aliases: ["sanskrit", "sanskrut", "san"] },
];

export const LANGUAGE_BY_CODE: Record<ReportLanguage, ReportLanguageOption> = REPORT_LANGUAGES.reduce(
  (acc, item) => {
    acc[item.code] = item;
    return acc;
  },
  {} as Record<ReportLanguage, ReportLanguageOption>
);

export function filterReportLanguages(query: string): ReportLanguageOption[] {
  const q = query.trim().toLowerCase();
  if (!q) return REPORT_LANGUAGES;
  return REPORT_LANGUAGES.filter(
    (lang) =>
      lang.name.toLowerCase().includes(q) ||
      lang.nativeName.toLowerCase().includes(q) ||
      lang.code.toLowerCase().includes(q) ||
      lang.aliases.some((alias) => alias.toLowerCase().includes(q))
  );
}

export function getLanguageDisplay(code?: ReportLanguage | null): string {
  if (!code) return "English";
  const opt = LANGUAGE_BY_CODE[code];
  return opt ? (opt.code === "en" ? "English" : `${opt.nativeName} (${opt.name})`) : String(code);
}

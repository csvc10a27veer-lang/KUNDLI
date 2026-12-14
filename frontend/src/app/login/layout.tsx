import type { Metadata } from "next";
import { Cinzel, Inter, Noto_Serif_Devanagari } from "next/font/google";

const notoDevanagari = Noto_Serif_Devanagari({
  subsets: ["devanagari", "latin"],
  weight: ["500", "700"],
  variable: "--font-devanagari",
  display: "swap",
});

const cinzel = Cinzel({
  subsets: ["latin"],
  weight: ["600", "700"],
  variable: "--font-cinzel",
  display: "swap",
});

const inter = Inter({
  subsets: ["latin"],
  weight: ["400", "500", "600", "700"],
  variable: "--font-inter",
  display: "swap",
});

export const metadata: Metadata = {
  title: "Sign In — Vedic Jyotish Sansthan Prayagraj",
  description: "Authorized staff sign-in for the Vedic Jyotish Sansthan Prayagraj Kundli Portal.",
};

export default function LoginLayout({ children }: { children: React.ReactNode }) {
  return (
    <div className={`${notoDevanagari.variable} ${cinzel.variable} ${inter.variable}`}>
      {children}
    </div>
  );
}

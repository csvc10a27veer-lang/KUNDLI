import { Cinzel, Inter, Noto_Serif_Devanagari } from "next/font/google";
import { LandingPage } from "@/components/LandingPage";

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

export default function HomePage() {
  return (
    <div className={`${notoDevanagari.variable} ${cinzel.variable} ${inter.variable}`}>
      <LandingPage />
    </div>
  );
}

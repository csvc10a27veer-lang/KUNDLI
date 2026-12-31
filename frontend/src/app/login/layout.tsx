import type { Metadata } from "next";
import "@fontsource/cinzel/600.css";
import "@fontsource/cinzel/700.css";
import "@fontsource/inter/400.css";
import "@fontsource/inter/500.css";
import "@fontsource/inter/600.css";
import "@fontsource/inter/700.css";
import "@fontsource/noto-serif-devanagari/500.css";
import "@fontsource/noto-serif-devanagari/700.css";

export const metadata: Metadata = {
  title: "Sign In — Vedic Jyotish Sansthan Prayagraj",
  description: "Authorized staff sign-in for the Vedic Jyotish Sansthan Prayagraj Kundli Portal.",
};

export default function LoginLayout({ children }: { children: React.ReactNode }) {
  return <>{children}</>;
}

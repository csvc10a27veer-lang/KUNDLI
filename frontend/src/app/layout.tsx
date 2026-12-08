import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Vedic Jyotish Sansthan Prayagraj — Kundli Studio",
  description: "Staff portal to generate, preview, save, download, and share branded Vedic Kundli PDFs.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body className="min-h-screen antialiased selection:bg-amber-200 selection:text-stone-900">
        {children}
      </body>
    </html>
  );
}

import type { Metadata } from "next";
import { Geist, Geist_Mono } from "next/font/google";

import "./globals.css";

/**
 * next/font self-hosts these at build time: no request to Google at runtime,
 * and no flash of unstyled text. The CSS variables are consumed by the
 * --font-sans / --font-mono tokens in globals.css.
 */
const sans = Geist({ variable: "--font-geist-sans", subsets: ["latin"] });
const mono = Geist_Mono({ variable: "--font-geist-mono", subsets: ["latin"] });

export const metadata: Metadata = {
  title: "Chatbot · trimming vs summarizing memory",
  description:
    "A chatbot that either forgets old turns or folds them into a running summary.",
};

export default function RootLayout({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en" className={`${sans.variable} ${mono.variable}`}>
      {/* overflow-hidden because this is a fixed-height shell: the transcript
          scrolls, the page itself never should */}
      <body className="overflow-hidden font-sans antialiased">{children}</body>
    </html>
  );
}

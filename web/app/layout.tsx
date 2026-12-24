import type { Metadata, Viewport } from "next";
import { Mukta } from "next/font/google";
import app from "../../app.config.json";
import "./globals.css";

// Mukta covers both Latin and Devanagari.
const mukta = Mukta({
  variable: "--font-mukta",
  subsets: ["latin", "devanagari"],
  weight: ["400", "600"],
});

export const metadata: Metadata = {
  title: app.name,
  description: app.tagline,
};

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="en" className={`${mukta.variable} h-full antialiased`}>
      <body className="min-h-full flex flex-col">{children}</body>
    </html>
  );
}

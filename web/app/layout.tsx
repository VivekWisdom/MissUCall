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

// Links in shared previews need the full address, which only the deployment knows.
const domain = process.env.VERCEL_PROJECT_PRODUCTION_URL;
const site = domain ? `https://${domain}` : `http://localhost:${process.env.PORT ?? 3000}`;

export const metadata: Metadata = {
  metadataBase: new URL(site),
  title: app.name,
  description: app.tagline,
  openGraph: { type: "website", siteName: app.name, title: app.name, description: app.tagline },
  twitter: { card: "summary_large_image" },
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

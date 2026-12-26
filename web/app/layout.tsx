import type { Metadata, Viewport } from "next";
import {
  Baloo_2,
  Hind_Guntur,
  Hind_Siliguri,
  Mukta,
  Mukta_Mahee,
  Mukta_Malar,
  Mukta_Vaani,
  Noto_Sans_Kannada,
  Noto_Sans_Malayalam,
  Noto_Sans_Oriya,
} from "next/font/google";
import app from "../../app.config.json";
import { PhoneApp } from "@/components/phone-app";
import "./globals.css";

// Mukta covers both Latin and Devanagari.
const mukta = Mukta({
  variable: "--font-mukta",
  subsets: ["latin", "devanagari"],
  weight: ["400", "600"],
});

// For headings, to match the letters in the logo. Other scripts use the fonts below.
const baloo = Baloo_2({
  variable: "--font-baloo",
  subsets: ["latin", "devanagari"],
  weight: ["600"],
});

// For the scripts Mukta lacks. Browsers fetch one only when a page has its letters.
const bengali = Hind_Siliguri({
  variable: "--font-bengali",
  weight: ["400", "600"],
  preload: false,
});

const tamil = Mukta_Malar({
  variable: "--font-tamil",
  weight: ["400", "600"],
  preload: false,
});

const telugu = Hind_Guntur({
  variable: "--font-telugu",
  weight: ["400", "600"],
  preload: false,
});

const kannada = Noto_Sans_Kannada({
  variable: "--font-kannada",
  weight: ["400", "600"],
  preload: false,
});

const malayalam = Noto_Sans_Malayalam({
  variable: "--font-malayalam",
  weight: ["400", "600"],
  preload: false,
});

const gujarati = Mukta_Vaani({
  variable: "--font-gujarati",
  weight: ["400", "600"],
  preload: false,
});

const gurmukhi = Mukta_Mahee({
  variable: "--font-gurmukhi",
  weight: ["400", "600"],
  preload: false,
});

const odia = Noto_Sans_Oriya({
  variable: "--font-odia",
  weight: ["400", "600"],
  preload: false,
});

const fonts = [mukta, baloo, bengali, tamil, telugu, kannada, malayalam, gujarati, gurmukhi, odia];

// Shared previews and search engines need the full address: the main one, wherever the page is seen.
// Links that people send are made in the browser, and keep the address they are on.
const online = process.env.VERCEL_PROJECT_PRODUCTION_URL !== undefined;
const site = online ? app.site : `http://localhost:${process.env.PORT ?? 3000}`;

export const metadata: Metadata = {
  metadataBase: new URL(site),
  title: app.name,
  description: app.tagline,
  openGraph: { type: "website", siteName: app.name, title: `${app.name}: ${app.hook}`, description: app.tagline },
  twitter: { card: "summary_large_image" },
};

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="en" className={`${fonts.map((font) => font.variable).join(" ")} h-full antialiased`}>
      <body className="min-h-full flex flex-col">
        {children}
        <PhoneApp />
      </body>
    </html>
  );
}

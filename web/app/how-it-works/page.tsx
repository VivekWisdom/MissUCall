import type { Metadata } from "next";
import { Landing } from "@/components/landing/landing";

export const metadata: Metadata = { title: "How it works", alternates: { canonical: "/" } };

/** For someone who already has a space. Everyone else gets the landing page here. */
export default function HowItWorksPage() {
  return <Landing inside />;
}

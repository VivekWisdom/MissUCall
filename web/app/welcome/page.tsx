import type { Metadata } from "next";
import { Landing } from "@/components/landing/landing";
import app from "../../../app.config.json";

export const metadata: Metadata = {
  title: `${app.name}: ${app.tagline}`,
  description:
    "Send someone you love a call link. When they open it, an AI says hello for you. If you’re both free, it connects you and the AI leaves. If you’re busy, an AI companion chats and tells you how they are.",
  alternates: { canonical: "/" },
};

/** Shown at / and /how-it-works to anyone without a space. See the rewrites in next.config.ts. */
export default function WelcomePage() {
  return <Landing />;
}

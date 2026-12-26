import type { Metadata } from "next";
import { Suspense } from "react";
import { asCallLanguage } from "@/lib/call-languages";
import app from "../../../app.config.json";
import { MessageScreen } from "./message-screen";

export const metadata: Metadata = { title: app.name, robots: { index: false } };

export default function MessagePage({ searchParams }: PageProps<"/message">) {
  return (
    <Suspense>
      {searchParams.then((query) => (
        <MessageScreen language={asCallLanguage(query.in)} />
      ))}
    </Suspense>
  );
}

import type { Metadata } from "next";
import { Suspense } from "react";
import app from "../../../app.config.json";
import { AppScreen } from "./app-screen";

export const metadata: Metadata = {
  title: app.name,
  robots: { index: false },
  // The code is in the address, so no other site may be told it.
  referrer: "no-referrer",
};

export default function AppPage({ searchParams }: PageProps<"/app">) {
  return (
    <Suspense>
      {searchParams.then(({ code }) => (
        <AppScreen code={typeof code === "string" ? code : ""} />
      ))}
    </Suspense>
  );
}

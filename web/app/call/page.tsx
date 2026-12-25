import { Suspense } from "react";
import { asCallLanguage } from "@/lib/call-languages";
import { CallScreen } from "./call-screen";

export default function CallPage({ searchParams }: PageProps<"/call">) {
  return (
    <Suspense>
      {searchParams.then((query) => (
        <CallScreen language={asCallLanguage(query.in)} />
      ))}
    </Suspense>
  );
}

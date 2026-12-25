import { Suspense } from "react";
import { Nav } from "@/components/nav";
import { LanguageChoice, Screens } from "@/components/screens";

export default function AppLayout({ children }: { children: React.ReactNode }) {
  return (
    <Screens>
      <main className="mx-auto flex w-full max-w-md flex-1 flex-col gap-8 px-6 py-10">
        {children}
        <LanguageChoice />
      </main>
      <Suspense>
        <Nav />
      </Suspense>
    </Screens>
  );
}

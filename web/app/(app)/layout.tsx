import { Suspense } from "react";
import { IncomingCall } from "@/components/incoming-call";
import { Nav } from "@/components/nav";
import { Screens } from "@/components/screens";

export default function AppLayout({ children }: { children: React.ReactNode }) {
  return (
    <Screens>
      <IncomingCall />
      <main className="mx-auto flex w-full max-w-md flex-1 flex-col gap-8 px-6 py-10">
        {children}
      </main>
      <Suspense>
        <Nav />
      </Suspense>
    </Screens>
  );
}

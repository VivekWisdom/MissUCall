import { Suspense } from "react";
import { Nav } from "@/components/nav";

export default function AppLayout({ children }: { children: React.ReactNode }) {
  return (
    <>
      <main className="mx-auto flex w-full max-w-md flex-1 flex-col gap-8 px-6 py-10">
        {children}
      </main>
      <Suspense>
        <Nav />
      </Suspense>
    </>
  );
}

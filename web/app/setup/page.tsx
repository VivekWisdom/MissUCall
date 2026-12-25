import type { Metadata } from "next";
import { Fresh } from "@/components/fresh";
import { SetupScreen } from "./setup-screen";

export const metadata: Metadata = { title: "Setting up" };

export default function SetupPage() {
  return (
    <main className="mx-auto flex w-full max-w-md flex-1 flex-col gap-8 px-6 py-8">
      <Fresh>
        <SetupScreen />
      </Fresh>
    </main>
  );
}

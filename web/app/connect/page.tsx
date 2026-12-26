import type { Metadata } from "next";
import app from "../../../app.config.json";
import { Fresh } from "@/components/fresh";
import { Screens } from "@/components/screens";
import { ConnectScreen } from "./connect-screen";

export const metadata: Metadata = {
  title: app.name,
  robots: { index: false },
  referrer: "no-referrer",
};

export default function ConnectPage() {
  return (
    <main className="mx-auto flex w-full max-w-md flex-1 flex-col gap-8 px-6 py-8">
      <Screens>
        <Fresh>
          <ConnectScreen />
        </Fresh>
      </Screens>
    </main>
  );
}

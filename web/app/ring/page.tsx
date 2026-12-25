import { Suspense } from "react";
import { Fresh } from "@/components/fresh";
import { RingScreen } from "./ring-screen";

export default function RingPage({ searchParams }: PageProps<"/ring">) {
  return (
    <Suspense>
      {searchParams.then(({ person, setup }) => (
        <Fresh>
          <RingScreen
            personId={typeof person === "string" ? person : null}
            inSetup={setup === "1"}
          />
        </Fresh>
      ))}
    </Suspense>
  );
}

import { Suspense } from "react";
import { Fresh } from "@/components/fresh";
import { PersonScreen } from "./person-screen";

export default function PersonPage({ params }: PageProps<"/people/[id]">) {
  return (
    <Suspense fallback={<p className="text-lg text-muted">Loading…</p>}>
      {params.then(({ id }) => (
        <Fresh>
          <PersonScreen id={id} />
        </Fresh>
      ))}
    </Suspense>
  );
}

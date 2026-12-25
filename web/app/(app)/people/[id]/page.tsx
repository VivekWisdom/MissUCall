import { Suspense } from "react";
import { Fresh } from "@/components/fresh";
import { Loading } from "@/components/loading";
import { PersonScreen } from "./person-screen";

export default function PersonPage({ params }: PageProps<"/people/[id]">) {
  return (
    <Suspense fallback={<Loading />}>
      {params.then(({ id }) => (
        <Fresh>
          <PersonScreen id={id} />
        </Fresh>
      ))}
    </Suspense>
  );
}

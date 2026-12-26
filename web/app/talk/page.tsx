import type { Metadata } from "next";
import { Suspense } from "react";
import app from "../../../app.config.json";
import { Fresh } from "@/components/fresh";
import { Screens } from "@/components/screens";
import { AnswerScreen } from "./answer-screen";
import { TalkScreen } from "./talk-screen";

export const metadata: Metadata = { title: app.name };

/** With a person, the user rings them. Without one, someone rings the user: the call is after the #. */
export default function TalkPage({ searchParams }: PageProps<"/talk">) {
  return (
    <Screens>
      <main className="mx-auto flex w-full max-w-md flex-1 flex-col justify-between gap-8 px-6 py-10 text-center">
        <Suspense>
          {searchParams.then(({ person }) => (
            <Fresh>
              {typeof person === "string" ? <TalkScreen personId={person} /> : <AnswerScreen />}
            </Fresh>
          ))}
        </Suspense>
      </main>
    </Screens>
  );
}

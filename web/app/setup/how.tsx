"use client";

import { useState } from "react";
import { Wordmark } from "@/components/logo/wordmark";
import { hint, primary, title } from "@/lib/ui";
import type { StepProps } from "./setup-screen";

const SCREENS = [
  {
    title: "You send them a call link",
    text: "Their phone doesn’t ring by itself. They tap your link, with nothing to install. An AI speaks first, in a copy of your voice if you record one, and always says it’s an AI.",
  },
  {
    title: "If you’re both free, you talk",
    text: "You get 25 seconds to join. Once you do, the AI leaves the call.",
  },
  {
    title: "If you’re busy, Meera keeps them company",
    text: "She’s an AI with her own voice. Afterwards you get a recap: how they seem, what they shared, and what to ask when you call.",
  },
];

export function How({ next }: StepProps) {
  const [at, setAt] = useState(0);
  const screen = SCREENS[at];
  return (
    <>
      <div className="flex flex-1 flex-col justify-center gap-4" aria-live="polite">
        {at === 0 && <Wordmark className="mb-6 h-12 self-start" />}
        <p className={hint}>
          {at + 1} of {SCREENS.length}
        </p>
        <h1 className={title}>{screen.title}</h1>
        <p className="text-2xl">{screen.text}</p>
      </div>
      <button
        type="button"
        className={primary}
        onClick={() => (at + 1 < SCREENS.length ? setAt(at + 1) : next())}
      >
        Next
      </button>
    </>
  );
}

"use client";

import { useState } from "react";
import app from "../../../app.config.json";
import { hint, primary, title } from "@/lib/ui";
import type { StepProps } from "./setup-screen";

const SCREENS = [
  {
    title: "It rings them for you",
    text: `${app.name} calls the people you love. It can open in a copy of your voice, and it always says it’s an AI.`,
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

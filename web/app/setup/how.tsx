"use client";

import { useState } from "react";
import { Wordmark } from "@/components/logo/wordmark";
import { useWords } from "@/components/screens";
import { hint, primary, title } from "@/lib/ui";
import type { StepProps } from "./setup-screen";

export function How({ next }: StepProps) {
  const words = useWords();
  const t = words.how;
  const [at, setAt] = useState(0);
  const parts = [
    { title: t.link, text: t.linkText },
    { title: t.talk, text: t.talkText },
    { title: t.jumbo, text: t.jumboText },
  ];
  const part = parts[at];
  return (
    <>
      <div className="flex flex-1 flex-col justify-center gap-4" aria-live="polite">
        {at === 0 && <Wordmark className="mb-6 h-12 self-start" />}
        <p className={hint}>{t.part(at + 1, parts.length)}</p>
        <h1 className={title}>{part.title}</h1>
        <p className="text-2xl">{part.text}</p>
      </div>
      <button
        type="button"
        className={primary}
        onClick={() => (at + 1 < parts.length ? setAt(at + 1) : next())}
      >
        {words.next}
      </button>
    </>
  );
}

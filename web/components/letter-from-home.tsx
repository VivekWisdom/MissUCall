"use client";

import { useState } from "react";
import type { Person } from "@/lib/people";
import { chip, heading, label, secondary } from "@/lib/ui";
import { KeepLetter } from "./keep-letter";
import { useWords } from "./screens";

type Props = { people: Pick<Person, "id" | "name" | "language">[]; onKept: () => void };

/** The way in to `KeepLetter`: for one person on their page, or anyone from the calendar. */
export function LetterFromHome({ people, onKept }: Props) {
  const words = useWords();
  const t = words.letter;
  const [open, setOpen] = useState(false);
  const [kept, setKept] = useState(false);
  const [chosen, setChosen] = useState<number | null>(null);
  const person = people.length === 1 ? people[0] : people.find((one) => one.id === chosen);

  return (
    <section className="flex flex-col gap-4 rounded-3xl bg-white p-5 shadow-sm shadow-foreground/10">
      <h2 className={`${heading} flex items-center gap-3`}>
        <svg
          viewBox="0 0 24 24"
          aria-hidden
          className="size-8 shrink-0 fill-none stroke-accent stroke-2"
        >
          <rect x="3" y="5" width="18" height="14" rx="2" />
          <polyline points="3.5 7 12 13.5 20.5 7" strokeLinejoin="round" />
        </svg>
        {t.title}
      </h2>
      {kept && (
        <p role="status" className="text-xl">
          {words.moment.kept}
        </p>
      )}
      {!open && (
        <button
          type="button"
          className={secondary}
          onClick={() => {
            setKept(false);
            setOpen(true);
          }}
        >
          {t.add}
        </button>
      )}
      {open && people.length > 1 && (
        <fieldset>
          <legend className={`${label} mb-3`}>{t.whose}</legend>
          <div className="flex flex-wrap gap-2">
            {people.map((one) => (
              <label key={one.id} className={chip}>
                <input
                  type="radio"
                  name="whose"
                  className="sr-only"
                  checked={one.id === chosen}
                  onChange={() => setChosen(one.id)}
                />
                {one.name}
              </label>
            ))}
          </div>
        </fieldset>
      )}
      {open && person && (
        <KeepLetter
          key={person.id}
          person={person}
          onClose={() => setOpen(false)}
          onKept={() => {
            setOpen(false);
            setKept(true);
            onKept();
          }}
        />
      )}
    </section>
  );
}

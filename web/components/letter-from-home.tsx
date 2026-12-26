"use client";

import { useState } from "react";
import type { Person } from "@/lib/people";
import { card, chip, heading, label, secondary } from "@/lib/ui";
import { Envelope } from "./envelope";
import { KeepLetter } from "./keep-letter";
import { useWords } from "./screens";

type Props = {
  people: Pick<Person, "id" | "name">[];
  onKept: () => void;
  /** Already behind a line of this name, so without one of its own. */
  bare?: boolean;
};

/** The way in to `KeepLetter`: for one person on their page, or anyone from the calendar. */
export function LetterFromHome({ people, onKept, bare }: Props) {
  const words = useWords();
  const t = words.letter;
  const alone = people.length === 1; // nobody to choose, so nothing to open first
  const [opened, setOpened] = useState(false);
  const open = alone || opened;
  const [reads, setReads] = useState(0); // a fresh start after each one that is kept
  const [kept, setKept] = useState(false);
  const [chosen, setChosen] = useState<number | null>(null);
  const person = alone ? people[0] : people.find((one) => one.id === chosen);

  return (
    <section className={`${card} flex flex-col gap-4`}>
      {!bare && (
        <h2 className={`${heading} flex items-center gap-3`}>
          <Envelope />
          {t.title}
        </h2>
      )}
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
            setOpened(true);
          }}
        >
          {t.add}
        </button>
      )}
      {open && !alone && (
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
          key={`${person.id}-${reads}`}
          person={person}
          onStart={() => setKept(false)}
          onClose={alone ? undefined : () => setOpened(false)}
          onKept={() => {
            setOpened(false);
            setReads(reads + 1);
            setKept(true);
            onKept();
          }}
        />
      )}
    </section>
  );
}

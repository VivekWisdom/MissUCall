"use client";

import { useState } from "react";
import { api, useLoad } from "@/lib/api";
import { langOf } from "@/lib/languages";
import type { Person } from "@/lib/people";
import { dayAndMonth } from "@/lib/times";
import { card, heading, hint, quiet } from "@/lib/ui";
import { Chevron } from "./chevron";
import { Envelope } from "./envelope";
import { ForJumbo } from "./for-jumbo";
import { KeepMoment } from "./keep-moment";
import { LetterFromHome } from "./letter-from-home";
import { MemoryCard } from "./memory-card";
import { useWords } from "./screens";

type Moment = {
  id: number;
  text: string;
  created_at: string;
  is_letter: boolean;
  for_jumbo: string | null;
  told_at: string | null;
};
type Props = { person: Person; onChange: () => void };

/** What the user has kept about someone, on that person's page. */
export function Moments({ person, onChange }: Props) {
  const words = useWords();
  const t = words.moment;
  const path = `/api/people/${person.id}/moments`;
  const { data: kept, reload: readAgain } = useLoad<Moment[]>(path);
  const reload = () => {
    readAgain();
    onChange();
  };
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(false);

  async function remove(id: number) {
    setBusy(true);
    setError(false);
    try {
      await api(`${path}/${id}`, { method: "DELETE" });
      reload();
    } catch {
      setError(true);
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <section className={`${card} flex flex-col gap-4`}>
        <h2 className={heading}>{t.title}</h2>
        {error && (
          <p role="alert" className="text-xl text-danger">
            {words.didntSave}
          </p>
        )}
        {kept && kept.length > 0 && (
          <ul className="flex flex-col divide-y divide-foreground/10">
            {kept.map(({ id, text, created_at, is_letter, for_jumbo, told_at }) => (
              <li key={id}>
                <details className="group">
                  <summary className="flex min-h-14 cursor-pointer list-none items-center gap-3 text-xl focus-visible:outline-4 focus-visible:outline-foreground [&::-webkit-details-marker]:hidden">
                    {is_letter && <Envelope small />}
                    <span lang={langOf(text)} className="min-w-0 flex-1 truncate group-open:hidden">
                      {text}
                    </span>
                    <span className={`${hint} hidden flex-1 group-open:block`}>
                      {[dayAndMonth(new Date(created_at), words), is_letter && words.letter.from]
                        .filter(Boolean)
                        .join(" · ")}
                    </span>
                    <span className="text-muted group-open:rotate-90">
                      <Chevron />
                    </span>
                  </summary>
                  <p lang={langOf(text)} className="text-xl whitespace-pre-line">
                    {text}
                  </p>
                  {person.is_adult && ( // Jumbo never chats with anyone under 18
                    <ForJumbo
                      path={`${path}/${id}`}
                      text={text}
                      isLetter={is_letter}
                      allowed={for_jumbo}
                      told={told_at}
                      onChange={reload}
                    />
                  )}
                  {!is_letter && <MemoryCard text={text} date={created_at} name={person.name} />}
                  <button
                    type="button"
                    disabled={busy}
                    onClick={() => remove(id)}
                    className={`${quiet} mb-2`}
                  >
                    {t.remove}
                  </button>
                </details>
              </li>
            ))}
          </ul>
        )}
        <KeepMoment person={person} onKept={reload} />
      </section>
      <LetterFromHome people={[person]} onKept={reload} />
    </>
  );
}

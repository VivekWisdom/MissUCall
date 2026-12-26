"use client";

import { useState } from "react";
import { api, useLoad } from "@/lib/api";
import { langOf } from "@/lib/languages";
import type { Person } from "@/lib/people";
import { dayAndMonth } from "@/lib/times";
import { heading, hint, quiet } from "@/lib/ui";
import { KeepMoment } from "./keep-moment";
import { LetterFromHome } from "./letter-from-home";
import { useWords } from "./screens";

type Moment = { id: number; text: string; created_at: string; is_letter: boolean };
type Props = { person: Person };

/** What the user has kept about someone, on that person's page. */
export function Moments({ person }: Props) {
  const words = useWords();
  const t = words.moment;
  const path = `/api/people/${person.id}/moments`;
  const { data: kept, reload } = useLoad<Moment[]>(path);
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
      <section className="flex flex-col gap-4">
        <h2 className={heading}>{t.title}</h2>
        {error && (
          <p role="alert" className="text-xl text-danger">
            {words.didntSave}
          </p>
        )}
        {kept && kept.length > 0 && (
          <ul className="flex flex-col gap-3 text-xl">
            {kept.map(({ id, text, created_at, is_letter }) => (
              <li key={id}>
                <p lang={langOf(text)} className="whitespace-pre-line">
                  {text}
                </p>
                <p className={`${hint} flex items-center gap-4`}>
                  {[dayAndMonth(new Date(created_at), words), is_letter && words.letter.from]
                    .filter(Boolean)
                    .join(" · ")}
                  <button type="button" disabled={busy} onClick={() => remove(id)} className={quiet}>
                    {t.remove}
                  </button>
                </p>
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

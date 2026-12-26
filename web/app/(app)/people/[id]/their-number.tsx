"use client";

import { type FormEvent, useState } from "react";
import { useWords } from "@/components/screens";
import { ApiError, api, useLoad } from "@/lib/api";
import type { Me, Person } from "@/lib/people";
import { field, heading, hint, label, quiet, secondary } from "@/lib/ui";

/** So that the AI knows them when they ring the user's number. Only its ending ever comes back. */
export function TheirNumber({ person, onDone }: { person: Person; onDone: () => void }) {
  const words = useWords();
  const t = words.line;
  const { data: me } = useLoad<Me>("/api/me");
  const [changing, setChanging] = useState(false);
  const [busy, setBusy] = useState(false);
  const [problem, setProblem] = useState<string | null>(null);
  if (!me?.has_line) return null;

  async function save(phone: string) {
    setBusy(true);
    setProblem(null);
    try {
      await api(`/api/people/${person.id}`, { method: "PATCH", json: { phone } });
      setChanging(false);
      onDone();
    } catch (error) {
      const status = error instanceof ApiError ? error.status : 0;
      const taken = error instanceof ApiError && error.detail === "phone_taken";
      setProblem(taken ? t.taken : status === 422 ? t.wrong : words.didntSave);
    } finally {
      setBusy(false);
    }
  }

  function send(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    save(String(new FormData(event.currentTarget).get("phone")));
  }

  return (
    <section className="flex flex-col gap-4">
      <h2 className={heading}>{t.title}</h2>
      <p className="text-xl">
        {t.about} {person.is_adult && t.chats}
      </p>
      {problem && (
        <p role="alert" className="text-xl text-danger">
          {problem}
        </p>
      )}
      {person.phone_ending && !changing ? (
        <>
          <p className="text-xl font-semibold">{t.ending(person.phone_ending)}</p>
          <div className="flex flex-wrap gap-x-6">
            <button type="button" disabled={busy} className={quiet} onClick={() => setChanging(true)}>
              {t.change}
            </button>
            <button type="button" disabled={busy} className={quiet} onClick={() => save("")}>
              {t.forget}
            </button>
          </div>
        </>
      ) : (
        <form onSubmit={send} className="flex flex-col gap-4">
          <label className="flex flex-col gap-2">
            <span className={label}>{t.number}</span>
            <input
              name="phone"
              type="tel"
              required
              maxLength={24}
              autoComplete="off"
              className={field}
            />
            <span className={hint}>{t.kept}</span>
          </label>
          <button type="submit" disabled={busy} className={secondary}>
            {words.save}
          </button>
          {changing && (
            <button type="button" className={quiet} onClick={() => setChanging(false)}>
              {words.cancel}
            </button>
          )}
        </form>
      )}
    </section>
  );
}

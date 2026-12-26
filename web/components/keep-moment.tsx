"use client";

import { useState } from "react";
import { api, limitReached } from "@/lib/api";
import { field, hint, label, primary, quiet, secondary } from "@/lib/ui";
import { Record } from "./record";
import { useWords } from "./screens";

const LONGEST = 400; // as in core/month.py

type Props = { person: { id: number; name: string }; onKept?: () => void };

/** One thing to remember, said or typed. Nothing is saved until they press Save. */
export function KeepMoment({ person, onKept }: Props) {
  const words = useWords();
  const t = words.moment;
  const path = `/api/people/${person.id}/moments`;
  const [text, setText] = useState<string | null>(null);
  const [rough, setRough] = useState(false);
  const [busy, setBusy] = useState(false);
  const [kept, setKept] = useState(false);
  const [error, setError] = useState<string | null>(null);

  if (kept) {
    return (
      <p role="status" className="text-xl">
        {t.kept}
      </p>
    );
  }

  async function save(event: React.FormEvent) {
    event.preventDefault();
    if (!text?.trim()) return;
    setBusy(true);
    setError(null);
    try {
      await api(path, { method: "POST", json: { text } });
      setText(null);
      if (onKept) onKept();
      else setKept(true);
    } catch (reason) {
      setError(limitReached(reason, words) ?? words.didntSave);
    } finally {
      setBusy(false);
    }
  }

  if (text === null) {
    return (
      <div className="flex flex-col gap-3">
        <p className="text-xl">{t.ask(person.name)}</p>
        <Record
          atOnce
          calm
          seconds={28}
          start={t.say}
          save={words.save}
          saving={words.calendar.writing}
          onSave={async (clip) => {
            const heard = await api<{ text: string; rough: boolean }>(`${path}/hear`, {
              method: "POST",
              body: clip,
            });
            setRough(heard.rough);
            setText(heard.text);
          }}
        />
        <button
          type="button"
          className={secondary}
          onClick={() => {
            setRough(false);
            setText("");
          }}
        >
          {t.type}
        </button>
        <p className={hint}>{words.calendar.notKept}</p>
      </div>
    );
  }
  return (
    <form onSubmit={save} className="flex flex-col gap-3">
      <label className="flex flex-col gap-2">
        <span className={label}>{t.yours}</span>
        <textarea
          className={`${field} py-3`}
          rows={4}
          maxLength={LONGEST}
          value={text}
          onChange={(event) => setText(event.target.value)}
        />
      </label>
      {rough && <p className="text-lg font-semibold">{t.rough}</p>}
      <p className={hint}>{t.where}</p>
      {error && (
        <p role="alert" className="text-xl text-danger">
          {error}
        </p>
      )}
      <button type="submit" disabled={busy || !text.trim()} className={primary}>
        {words.save}
      </button>
      <button type="button" onClick={() => setText(null)} disabled={busy} className={quiet}>
        {words.cancel}
      </button>
    </form>
  );
}

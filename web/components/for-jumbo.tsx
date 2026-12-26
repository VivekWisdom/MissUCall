"use client";

import { useState } from "react";
import { api, limitReached } from "@/lib/api";
import { langOf } from "@/lib/languages";
import { dayAndMonth } from "@/lib/times";
import { field, hint, label, primary, quiet } from "@/lib/ui";
import { useWords } from "./screens";

const LONGEST = 400; // as in core/month.py

type Props = {
  /** The API path of the kept thing. */
  path: string;
  text: string;
  isLetter: boolean;
  /** What the AI may bring up now. Null: nothing. */
  allowed: string | null;
  /** When the AI brought it up. Later calls leave it out. */
  told: string | null;
  onChange: () => void;
};

/** Lets the AI bring up one kept thing. For a letter, the user approves a short note first. */
export function ForJumbo({ path, text, isLetter, allowed, told, onChange }: Props) {
  const words = useWords();
  const t = words.moment;
  const [note, setNote] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function attempt(work: () => Promise<void>) {
    setBusy(true);
    setError(null);
    try {
      await work();
    } catch (reason) {
      setError(limitReached(reason, words) ?? words.didntSave);
    } finally {
      setBusy(false);
    }
  }

  const allow = (given: string | null) =>
    attempt(async () => {
      await api(`${path}/jumbo`, { method: "PUT", json: { text: given } });
      setNote(null);
      onChange();
    });

  function toggle() {
    if (note !== null) return setNote(null);
    if (allowed !== null) return void allow(null);
    if (!isLetter) return void allow(text);
    void attempt(async () => {
      // Without a draft, for example after the daily limit, they can still write it themselves.
      const draft = await api<{ text: string }>(`${path}/draft`, { method: "POST" }).catch(() => null);
      setNote(draft?.text ?? "");
    });
  }

  return (
    <div className="flex flex-col gap-3 py-3">
      <label className="flex items-start gap-4 text-xl">
        <input
          type="checkbox"
          checked={allowed !== null || note !== null}
          disabled={busy}
          onChange={toggle}
          className="mt-1 size-6 shrink-0 accent-accent"
        />
        <span>
          {t.jumbo}
          <span className={`block ${hint}`}>
            {allowed !== null && told ? t.told(dayAndMonth(new Date(told), words)) : t.jumboHint}
          </span>
        </span>
      </label>
      {busy && isLetter && allowed === null && note === null && (
        <p role="status" className="text-lg font-semibold">
          {words.calendar.writing}
        </p>
      )}
      {error && (
        <p role="alert" className="text-xl text-danger">
          {error}
        </p>
      )}
      {note === null && isLetter && allowed !== null && (
        <p className={hint}>
          {t.jumboNote}
          <span lang={langOf(allowed)} className="block text-xl text-foreground">
            {allowed}
          </span>
        </p>
      )}
      {note !== null && (
        <form
          onSubmit={(event) => {
            event.preventDefault();
            if (note.trim()) void allow(note);
          }}
          className="flex flex-col gap-3"
        >
          <label className="flex flex-col gap-2">
            <span className={label}>{t.jumboNote}</span>
            <textarea
              className={`${field} py-3`}
              rows={4}
              maxLength={LONGEST}
              value={note}
              onChange={(event) => setNote(event.target.value)}
            />
          </label>
          <p className={hint}>{t.jumboCheck}</p>
          <button type="submit" disabled={busy || !note.trim()} className={primary}>
            {words.save}
          </button>
          <button type="button" disabled={busy} onClick={() => setNote(null)} className={quiet}>
            {words.cancel}
          </button>
        </form>
      )}
    </div>
  );
}

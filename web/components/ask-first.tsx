"use client";

import { useState } from "react";
import { api } from "@/lib/api";
import { htmlLang } from "@/lib/languages";
import type { Person } from "@/lib/people";
import { messageAsking } from "@/lib/to-them";
import { hint, primary, secondary } from "@/lib/ui";
import app from "../../app.config.json";
import { useWords } from "./screens";

type Props = {
  person: Person;
  /** They agreed before, so they know what it is about. */
  again?: boolean;
  onDone: () => void;
};

/** Consent comes from the person. The user only notes it here. */
export function AskFirst({ person, again, onDone }: Props) {
  const words = useWords();
  const t = words.askFirst;
  const [saidYes, setSaidYes] = useState(false);
  const [busy, setBusy] = useState(false);
  const [failed, setFailed] = useState(false);
  const [copied, setCopied] = useState(false);
  const text = messageAsking(person.language, person.name, person.is_adult, app.name);

  async function save() {
    setBusy(true);
    setFailed(false);
    try {
      await api(`/api/people/${person.id}/consent`, { method: "POST", json: { agreed: true } });
      onDone();
    } catch {
      setFailed(true);
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      {!again && <p className="text-xl">{person.is_adult ? t.adult : t.minor}</p>}
      {!again && (
        <details className="flex flex-col gap-3">
          <summary className="cursor-pointer text-xl font-semibold">{t.message}</summary>
          <p lang={htmlLang(person.language)} className="border-l-4 border-accent py-1 pl-4 text-xl">
            {text}
          </p>
          <button
            type="button"
            className={`${secondary} mt-3`}
            onClick={() => navigator.clipboard.writeText(text).then(() => setCopied(true))}
          >
            {copied ? words.copied : t.copyMessage}
          </button>
        </details>
      )}
      <label className="flex items-start gap-4 text-xl">
        <input
          type="checkbox"
          checked={saidYes}
          onChange={(event) => setSaidYes(event.target.checked)}
          className="mt-1 size-6 shrink-0 accent-accent"
        />
        {!person.is_adult
          ? t.bothSaidYes(person.name)
          : again
            ? t.stillYes(person.name)
            : t.saidYes(person.name)}
      </label>
      {failed && (
        <p role="alert" className="text-xl text-danger">
          {words.didntSave}
        </p>
      )}
      <button type="button" disabled={busy || !saidYes} className={primary} onClick={save}>
        {t.save}
      </button>
      {!again && <p className={hint}>{t.untilThen}</p>}
    </>
  );
}

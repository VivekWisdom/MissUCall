"use client";

import { useState } from "react";
import { api } from "@/lib/api";
import type { Person } from "@/lib/people";
import { messageAsking } from "@/lib/to-them";
import { hint, primary, secondary } from "@/lib/ui";

/** Consent comes from the person. The user only notes it here. */
export function AskFirst({ person, onDone }: { person: Person; onDone: () => void }) {
  const [saidYes, setSaidYes] = useState(false);
  const [busy, setBusy] = useState(false);
  const [failed, setFailed] = useState(false);
  const [copied, setCopied] = useState(false);
  const text = messageAsking(person.language, person.name, person.is_adult);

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
      <p className="text-xl">
        Tell them you’ll sometimes send a link for a call. When they open it, an AI speaks first,
        maybe in a copy of your voice, and always says it’s an AI. It passes on what they share
        {person.is_adult && " and how they seem"}, except what they ask it to keep. They can say
        “stop calling me” at any time.
      </p>
      <details className="flex flex-col gap-3">
        <summary className="cursor-pointer text-xl font-semibold">A message you can send them</summary>
        <p lang={person.language} className="border-l-4 border-accent py-1 pl-4 text-xl">
          {text}
        </p>
        <button
          type="button"
          className={`${secondary} mt-3`}
          onClick={() => navigator.clipboard.writeText(text).then(() => setCopied(true))}
        >
          {copied ? "Copied" : "Copy the message"}
        </button>
      </details>
      <label className="flex items-start gap-4 text-xl">
        <input
          type="checkbox"
          checked={saidYes}
          onChange={(event) => setSaidYes(event.target.checked)}
          className="mt-1 size-6 shrink-0 accent-accent"
        />
        I told {person.name} this, and they said yes.
      </label>
      {failed && (
        <p role="alert" className="text-xl text-danger">
          That didn’t save. Try again.
        </p>
      )}
      <button type="button" disabled={busy || !saidYes} className={primary} onClick={save}>
        Save their yes
      </button>
      <p className={hint}>Until then, you can’t call them from here.</p>
    </>
  );
}

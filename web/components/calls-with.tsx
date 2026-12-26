"use client";

import { useState } from "react";
import { api } from "@/lib/api";
import type { CallLanguage } from "@/lib/call-languages";
import type { Person } from "@/lib/people";
import { CallLanguagePicker } from "./call-language";
import { useWords } from "./screens";

/** The language one person is called in. It saves as soon as it is chosen. */
export function CallsWith({ person, offered }: { person: Person; offered: CallLanguage[] }) {
  const words = useWords();
  const [language, setLanguage] = useState(person.language);
  const [busy, setBusy] = useState(false);
  const [failed, setFailed] = useState(false);

  async function change(wanted: CallLanguage) {
    setLanguage(wanted);
    setBusy(true);
    setFailed(false);
    try {
      await api(`/api/people/${person.id}`, { method: "PATCH", json: { language: wanted } });
    } catch {
      setLanguage(language);
      setFailed(true);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="flex flex-col gap-2">
      <CallLanguagePicker
        title={words.settings.callsWith(person.name)}
        value={language}
        offered={offered}
        disabled={busy}
        onChange={change}
      />
      {failed && (
        <p role="alert" className="text-xl text-danger">
          {words.didntSave}
        </p>
      )}
    </div>
  );
}

"use client";

import { useState } from "react";
import { api } from "@/lib/api";
import { CALL_LANGUAGE, type CallLanguage } from "@/lib/call-languages";
import { htmlLang } from "@/lib/languages";
import type { Person } from "@/lib/people";
import { field, hint, label } from "@/lib/ui";
import { Marked } from "./marked";
import { useWords } from "./screens";

type Props = {
  title: string;
  value: CallLanguage;
  /** The ones that are switched on, from the API. */
  offered: CallLanguage[];
  disabled?: boolean;
  onChange: (language: CallLanguage) => void;
};

export function CallLanguagePicker({ title, value, offered, disabled, onChange }: Props) {
  const { callLanguage: t, callLanguages: names } = useWords();
  return (
    <div className="flex flex-col gap-2">
      <label className="flex flex-col gap-2">
        <span className={label}>{title}</span>
        <select
          value={value}
          disabled={disabled}
          onChange={(event) => onChange(event.target.value as CallLanguage)}
          className={field}
        >
          {/* One that was switched off since still shows, so that nothing changes unseen. */}
          {[...new Set([...offered, value])].map((one) => (
            <option key={one} value={one} disabled={!offered.includes(one)}>
              {CALL_LANGUAGE[one].isNew ? t.newName(names[one]) : names[one]}
            </option>
          ))}
        </select>
      </label>
      {offered.includes(value) && CALL_LANGUAGE[value].isNew && (
        <p className={hint}>{t.isNew(names[value])}</p>
      )}
    </div>
  );
}

/** The language to try a practice call in. Saved at once, and their made-up name changes with it. */
export function usePracticeLanguage(person: Person | undefined, reload: () => void) {
  const [picked, setPicked] = useState<CallLanguage | null>(null);
  const [saving, setSaving] = useState(false);
  const [failed, setFailed] = useState(false);
  const [seen, setSeen] = useState(person);
  if (person !== seen && !saving) {
    // Loaded again, perhaps after a change on their own page: what is saved counts.
    setSeen(person);
    setPicked(null);
  }
  const language = picked ?? person?.language ?? "hi";

  async function pick(wanted: CallLanguage) {
    if (!person || saving) return;
    setPicked(wanted);
    setSaving(true);
    setFailed(false);
    try {
      await api(`/api/people/${person.id}`, { method: "PATCH", json: { language: wanted } });
      reload();
    } catch {
      setPicked(null);
      setFailed(true);
    } finally {
      setSaving(false);
    }
  }
  return { language, saving, failed, pick };
}

export function PracticeLanguage({
  practice: { language, failed, pick },
  offered,
  disabled,
}: Pick<Props, "offered" | "disabled"> & { practice: ReturnType<typeof usePracticeLanguage> }) {
  const t = useWords();
  return (
    <>
      <CallLanguagePicker
        title={t.callLanguage.tryWhich}
        value={language}
        offered={offered}
        disabled={disabled}
        onChange={pick}
      />
      {failed && (
        <p role="alert" className="text-xl text-danger">
          {t.didntSave}
        </p>
      )}
    </>
  );
}

/** What to say on their side of a practice call. */
export function AnswerHint({ person, language }: { person: string; language: CallLanguage }) {
  const { callLanguage: t, callLanguages: names } = useWords();
  return (
    <Marked text={t.answerAs(person, names[language], CALL_LANGUAGE[language].yes)}>
      {(yes) => <span lang={htmlLang(language)}>{yes}</span>}
    </Marked>
  );
}

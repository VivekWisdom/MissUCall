"use client";

import { useId, useState } from "react";
import { api } from "@/lib/api";
import { CALL_LANGUAGE, type CallLanguage } from "@/lib/call-languages";
import type { Person } from "@/lib/people";
import { chip, hint, label } from "@/lib/ui";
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
  const group = useId(); // pages left open but hidden have pickers of their own
  return (
    <fieldset disabled={disabled} className="flex min-w-0 flex-col gap-3">
      <legend className={`${label} mb-2`}>{title}</legend>
      <div className="flex flex-wrap gap-2">
        {offered.map((one) => (
          <label key={one} className={chip}>
            <input
              type="radio"
              name={group}
              required
              className="sr-only"
              checked={one === value}
              onChange={() => onChange(one)}
            />
            {CALL_LANGUAGE[one].isNew ? t.newName(names[one]) : names[one]}
          </label>
        ))}
      </div>
      {offered.includes(value) && CALL_LANGUAGE[value].isNew && (
        <p className={hint}>{t.isNew(names[value])}</p>
      )}
    </fieldset>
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
      {(yes) => <span lang={language}>{yes}</span>}
    </Marked>
  );
}

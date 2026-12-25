"use client";

import { type FormEvent, useState } from "react";
import { Marked } from "@/components/marked";
import { useWords } from "@/components/screens";
import { api, explain, loadSound } from "@/lib/api";
import { CALL_LANGUAGE } from "@/lib/call-languages";
import { htmlLang } from "@/lib/languages";
import { likelyCallLanguage } from "@/lib/people";
import { field, hint, label, primary, secondary, title } from "@/lib/ui";
import type { StepProps } from "./setup-screen";

/** A name typed in other letters than the call's language uses can come out wrong. */
export function Name({ me, reload, next }: StepProps) {
  const words = useWords();
  const t = words.setupName;
  const [name, setName] = useState(me.name);
  const [sound, setSound] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function save(then: () => Promise<void> | void, otherwise: string) {
    setBusy(true);
    setError(null);
    try {
      await api("/api/me", { method: "PATCH", json: { name } });
    } catch {
      setBusy(false);
      return setError(words.yourNameDidntSave);
    }
    try {
      await then();
    } catch (reason) {
      setError(explain(reason, otherwise, words));
    } finally {
      setBusy(false);
    }
  }

  function go(event: FormEvent) {
    event.preventDefault();
    void save(() => {
      reload();
      next();
    }, t.failed);
  }

  const likely = likelyCallLanguage(me);

  return (
    <form onSubmit={go} className="flex flex-1 flex-col justify-between gap-8">
      <div className="flex flex-col gap-6">
        <h1 className={title}>{t.title}</h1>
        <div className="flex flex-col gap-2">
          <label htmlFor="name" className={label}>
            {t.label}
          </label>
          <input
            id="name"
            required
            maxLength={40}
            value={name}
            onChange={(event) => {
              setName(event.target.value);
              setSound(null);
            }}
            autoComplete="off"
            className={field}
          />
          <p className={hint}>
            <Marked text={t.hint(CALL_LANGUAGE[likely].you)}>
              {(example) => <span lang={htmlLang(likely)}>{example}</span>}
            </Marked>
            {me.is_visitor && ` ${t.madeUp}`}
          </p>
        </div>
        {sound && (
          <audio controls autoPlay src={sound} className="w-full" aria-label={t.player} />
        )}
        <button
          type="button"
          disabled={busy || !name.trim()}
          className={secondary}
          onClick={() =>
            save(
              async () => setSound(await loadSound("/api/me/opening")),
              t.soundFailed,
            )
          }
        >
          {busy ? words.oneMoment : t.hear}
        </button>
        {error && (
          <p role="alert" className="text-xl text-danger">
            {error}
          </p>
        )}
      </div>
      <button type="submit" disabled={busy || !name.trim()} className={primary}>
        {words.next}
      </button>
    </form>
  );
}

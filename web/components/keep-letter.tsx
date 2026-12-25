"use client";

import { useEffect, useRef, useState } from "react";
import { api, ApiError, limitReached } from "@/lib/api";
import { ALL_LANGUAGES, LANGUAGES, type Language } from "@/lib/languages";
import { smaller } from "@/lib/photo";
import { field, hint, label, primary, quiet, secondary } from "@/lib/ui";
import type { Words } from "@/lib/words";
import { useWords } from "./screens";

const LONGEST = 4000; // as in core/letter.py

type Props = { person: { id: number; name: string; language: Language }; onKept: () => void };

function problem(reason: unknown, words: Words) {
  const limit = limitReached(reason, words);
  if (limit) return limit;
  const code = reason instanceof ApiError ? reason.code : null;
  const known = code === "photo" || code === "empty" || code === "paper";
  return words.letter[known ? code : "failed"];
}

/** A letter or a recipe from home, read from a photo. Only the corrected text is saved. */
export function KeepLetter({ person, onKept }: Props) {
  const words = useWords();
  const t = words.letter;
  const path = `/api/people/${person.id}`;
  const file = useRef<HTMLInputElement>(null);
  const [open, setOpen] = useState(false);
  const [language, setLanguage] = useState<Language>(person.language);
  const [photo, setPhoto] = useState<string | null>(null);
  const [text, setText] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => () => void (photo && URL.revokeObjectURL(photo)), [photo]);

  function close() {
    setOpen(false);
    setPhoto(null);
    setText(null);
    setError(null);
  }

  async function read(chosen: File | undefined) {
    if (!chosen) return;
    setBusy(true);
    setError(null);
    try {
      const body = await smaller(chosen).catch(() => {
        throw new ApiError(0, null, "photo");
      });
      setPhoto(URL.createObjectURL(body));
      const found = await api<{ text: string }>(`${path}/letters/read?language=${language}`, {
        method: "POST",
        body,
      });
      setText(found.text);
    } catch (reason) {
      setPhoto(null);
      setError(problem(reason, words));
    } finally {
      setBusy(false);
    }
  }

  async function save(event: React.FormEvent) {
    event.preventDefault();
    if (!text?.trim()) return;
    setBusy(true);
    setError(null);
    try {
      await api(`${path}/moments`, { method: "POST", json: { text, is_letter: true } });
      close();
      onKept();
    } catch (reason) {
      setError(limitReached(reason, words) ?? words.didntSave);
    } finally {
      setBusy(false);
    }
  }

  if (!open) {
    return (
      <button type="button" onClick={() => setOpen(true)} className={quiet}>
        {t.add}
      </button>
    );
  }

  const trouble = error && (
    <p role="alert" className="text-xl text-danger">
      {error}
    </p>
  );
  const picture = photo && (
    // eslint-disable-next-line @next/next/no-img-element -- it only exists in this browser
    <img src={photo} alt="" className="max-h-[70vh] w-full rounded-2xl object-contain" />
  );

  if (text === null) {
    return (
      <div className="flex flex-col gap-4 border-t border-foreground/10 pt-6">
        <p className="text-xl font-semibold">{t.papers}</p>
        <p className={hint}>{t.goes}</p>
        <label className="flex flex-col gap-2">
          <span className={label}>{t.language}</span>
          <select
            className={field}
            value={language}
            disabled={busy}
            onChange={(event) => setLanguage(event.target.value as Language)}
          >
            {ALL_LANGUAGES.map((one) => (
              <option key={one} value={one}>
                {LANGUAGES[one].own}
              </option>
            ))}
          </select>
        </label>
        {trouble}
        {picture}
        <input
          ref={file}
          type="file"
          accept="image/*"
          hidden
          onChange={(event) => {
            void read(event.target.files?.[0]);
            event.target.value = ""; // so that the same photo can be chosen again
          }}
        />
        <button
          type="button"
          disabled={busy}
          onClick={() => file.current?.click()}
          className={secondary}
        >
          {busy ? t.reading : t.choose}
        </button>
        <button type="button" disabled={busy} onClick={close} className={quiet}>
          {words.cancel}
        </button>
      </div>
    );
  }

  return (
    <form onSubmit={save} className="flex flex-col gap-4 border-t border-foreground/10 pt-6">
      {picture}
      <label className="flex flex-col gap-2">
        <span className={label}>{t.text}</span>
        <textarea
          className={`${field} py-3`}
          rows={10}
          maxLength={LONGEST}
          value={text}
          onChange={(event) => setText(event.target.value)}
        />
      </label>
      <p className="text-lg font-semibold">{t.check}</p>
      <p className={hint}>{words.moment.where}</p>
      {trouble}
      <button type="submit" disabled={busy || !text.trim()} className={primary}>
        {words.save}
      </button>
      <button type="button" disabled={busy} onClick={close} className={quiet}>
        {words.cancel}
      </button>
    </form>
  );
}

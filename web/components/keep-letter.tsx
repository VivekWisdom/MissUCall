"use client";

import { useEffect, useRef, useState } from "react";
import { api, ApiError, limitReached } from "@/lib/api";
import { smaller } from "@/lib/photo";
import { field, hint, label, primary, quiet, secondary } from "@/lib/ui";
import type { Words } from "@/lib/words";
import { useWords } from "./screens";

const LONGEST = 4000; // as in core/letter.py

type Props = {
  person: { id: number };
  onStart: () => void;
  onKept: () => void;
  /** Without it there is nothing to go back to, so there is no Cancel before a photo is read. */
  onClose?: () => void;
};

function problem(reason: unknown, words: Words) {
  const limit = limitReached(reason, words);
  if (limit) return limit;
  const code = reason instanceof ApiError ? reason.code : null;
  const known = code === "photo" || code === "empty" || code === "paper";
  return words.letter[known ? code : "failed"];
}

/** A letter or a recipe from home, read from a photo. Only the corrected text is saved. */
export function KeepLetter({ person, onStart, onKept, onClose }: Props) {
  const words = useWords();
  const t = words.letter;
  const path = `/api/people/${person.id}`;
  const camera = useRef<HTMLInputElement>(null);
  const library = useRef<HTMLInputElement>(null);
  const [photo, setPhoto] = useState<string | null>(null);
  const [text, setText] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => () => void (photo && URL.revokeObjectURL(photo)), [photo]);

  async function read(chosen: File | undefined) {
    if (!chosen) return;
    onStart();
    setBusy(true);
    setError(null);
    try {
      const body = await smaller(chosen).catch(() => {
        throw new ApiError(0, null, "photo");
      });
      setPhoto(URL.createObjectURL(body));
      const found = await api<{ text: string }>(`${path}/letters/read`, {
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
      onKept();
    } catch (reason) {
      setError(limitReached(reason, words) ?? words.didntSave);
      setBusy(false);
    }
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
    const input = {
      type: "file",
      accept: "image/*",
      hidden: true,
      onChange: (event: React.ChangeEvent<HTMLInputElement>) => {
        void read(event.target.files?.[0]);
        event.target.value = ""; // so that the same photo can be chosen again
      },
    };
    return (
      <div className="flex flex-col gap-4">
        <p className="text-lg font-semibold">{t.papers}</p>
        {trouble}
        {picture}
        {/* Asked for by itself, because Android offers only the photos already taken. */}
        <input ref={camera} capture="environment" {...input} />
        <input ref={library} {...input} />
        {busy ? (
          <p role="status" className="min-h-14 py-3 text-center text-xl font-semibold">
            {t.reading}
          </p>
        ) : (
          <div className="flex flex-col gap-3">
            <button
              type="button"
              onClick={() => camera.current?.click()}
              className={`${primary} text-xl! pointer-fine:hidden`} // a computer has no such camera
            >
              {t.take}
            </button>
            <button type="button" onClick={() => library.current?.click()} className={secondary}>
              {t.choose}
            </button>
          </div>
        )}
        <p className={hint}>{t.goes}</p>
        {onClose && (
          <button type="button" disabled={busy} onClick={onClose} className={quiet}>
            {words.cancel}
          </button>
        )}
      </div>
    );
  }

  return (
    <form onSubmit={save} className="flex flex-col gap-4">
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
      <button
        type="button"
        disabled={busy}
        onClick={() => {
          setText(null);
          setPhoto(null);
          setError(null);
          onClose?.();
        }}
        className={quiet}
      >
        {words.cancel}
      </button>
    </form>
  );
}

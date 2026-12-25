"use client";

import { useEffect, useRef, useState } from "react";
import { explain } from "@/lib/api";
import { isMicrophoneDenied } from "@/lib/call";
import { type Recording, startRecording } from "@/lib/recorder";
import { danger, hint, primary, quiet, secondary } from "@/lib/ui";
import { useWords } from "./screens";

type Props = {
  seconds: number;
  start: string;
  save: string;
  saving: string;
  /** Send the clip. A rejection is shown, and the clip can be recorded again. */
  onSave: (clip: Blob) => Promise<void>;
  onCancel?: () => void;
  /** Send it as soon as they stop, for words that are shown before anything is saved. */
  atOnce?: boolean;
  /** Where another button matters more. */
  calm?: boolean;
};

/** Record, listen back, then save. Without `atOnce`, nothing leaves the browser before Save. */
export function Record({ seconds, start, save, saving, onSave, onCancel, atOnce, calm }: Props) {
  const t = useWords();
  const [left, setLeft] = useState<number | null>(null);
  const [clip, setClip] = useState<{ blob: Blob; url: string } | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const recording = useRef<Recording | null>(null);

  useEffect(() => () => recording.current?.cancel(), []);

  async function record() {
    let said: Blob | null = null;
    setError(null);
    if (clip) URL.revokeObjectURL(clip.url);
    setClip(null);
    setBusy(true);
    let timer: ReturnType<typeof setInterval> | undefined;
    try {
      const current = await startRecording();
      recording.current = current;
      const started = Date.now();
      setLeft(seconds);
      timer = setInterval(() => {
        const remaining = seconds - (Date.now() - started) / 1000;
        if (remaining <= 0) current.stop();
        else setLeft(Math.ceil(remaining));
      }, 200);
      const blob = await current.done;
      if (atOnce) said = blob;
      else if (blob) setClip({ blob, url: URL.createObjectURL(blob) });
    } catch (reason) {
      setError(isMicrophoneDenied(reason) ? t.record.allowMicrophone : t.record.failed);
    } finally {
      clearInterval(timer);
      recording.current = null;
      setLeft(null);
      setBusy(false);
    }
    if (said) await send(said);
  }

  async function send(blob: Blob) {
    setBusy(true);
    setError(null);
    try {
      await onSave(blob);
    } catch (reason) {
      setError(explain(reason, t.record.didntSave, t));
    } finally {
      setBusy(false);
    }
  }

  if (left !== null) {
    return (
      <div className="flex flex-col gap-3">
        <p className="text-5xl font-semibold text-danger tabular-nums" aria-live="off">
          {left.toLocaleString(t.locale)}
        </p>
        <button type="button" onClick={() => recording.current?.stop()} className={danger}>
          {t.record.stop}
        </button>
      </div>
    );
  }
  return (
    <div className="flex flex-col gap-3">
      {clip && (
        <audio controls src={clip.url} className="w-full" aria-label={t.record.yours} />
      )}
      {error && (
        <p role="alert" className="text-xl text-danger">
          {error}
        </p>
      )}
      {clip && (
        <button type="button" onClick={() => send(clip.blob)} disabled={busy} className={primary}>
          {busy ? saving : save}
        </button>
      )}
      <button type="button" onClick={record} disabled={busy} className={clip || calm ? secondary : primary}>
        {clip ? t.record.again : atOnce && busy ? saving : start}
      </button>
      {onCancel && (
        <button type="button" onClick={onCancel} disabled={busy} className={quiet}>
          {t.cancel}
        </button>
      )}
      {!clip && <p className={hint}>{t.record.stopsAfter(seconds)}</p>}
    </div>
  );
}

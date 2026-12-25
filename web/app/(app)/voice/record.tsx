"use client";

import { useEffect, useRef, useState } from "react";
import { explain } from "@/lib/api";
import { isMicrophoneDenied } from "@/lib/call";
import { type Recording, startRecording } from "@/lib/recorder";
import { danger, hint, primary, quiet, secondary } from "@/lib/ui";

type Props = {
  seconds: number;
  start: string;
  save: string;
  saving: string;
  /** Send the clip. A rejection is shown, and the clip can be recorded again. */
  onSave: (clip: Blob) => Promise<void>;
  onCancel?: () => void;
};

/** Record, listen back, then save. Nothing leaves the browser before Save. */
export function Record({ seconds, start, save, saving, onSave, onCancel }: Props) {
  const [left, setLeft] = useState<number | null>(null);
  const [clip, setClip] = useState<{ blob: Blob; url: string } | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const recording = useRef<Recording | null>(null);

  useEffect(() => () => recording.current?.cancel(), []);

  async function record() {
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
      if (blob) setClip({ blob, url: URL.createObjectURL(blob) });
    } catch (reason) {
      setError(
        isMicrophoneDenied(reason)
          ? "Allow the microphone, then try again."
          : "That recording didn’t work. Try again.",
      );
    } finally {
      clearInterval(timer);
      recording.current = null;
      setLeft(null);
      setBusy(false);
    }
  }

  async function send() {
    if (!clip) return;
    setBusy(true);
    setError(null);
    try {
      await onSave(clip.blob);
    } catch (reason) {
      setError(explain(reason, "That didn’t save. Try again in a moment."));
    } finally {
      setBusy(false);
    }
  }

  if (left !== null) {
    return (
      <div className="flex flex-col gap-3">
        <p className="text-5xl font-semibold text-danger tabular-nums" aria-live="off">
          {left}
        </p>
        <button type="button" onClick={() => recording.current?.stop()} className={danger}>
          Stop
        </button>
      </div>
    );
  }
  return (
    <div className="flex flex-col gap-3">
      {clip && (
        <audio controls src={clip.url} className="w-full" aria-label="What you just recorded" />
      )}
      {error && (
        <p role="alert" className="text-xl text-danger">
          {error}
        </p>
      )}
      {clip && (
        <button type="button" onClick={send} disabled={busy} className={primary}>
          {busy ? saving : save}
        </button>
      )}
      <button type="button" onClick={record} disabled={busy} className={clip ? secondary : primary}>
        {clip ? "Record again" : start}
      </button>
      {onCancel && (
        <button type="button" onClick={onCancel} disabled={busy} className={quiet}>
          Cancel
        </button>
      )}
      {!clip && <p className={hint}>It stops by itself after {seconds} seconds.</p>}
    </div>
  );
}

"use client";

import { type FormEvent, Fragment, useState } from "react";
import { api, explain, loadSound } from "@/lib/api";
import { CALL_LANGUAGE } from "@/lib/call-languages";
import { field, hint, label, primary, secondary, title } from "@/lib/ui";
import type { StepProps } from "./setup-screen";

/** A name typed in other letters than the call's language uses can come out wrong. */
export function Name({ me, reload, next }: StepProps) {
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
      return setError("That name didn’t save. Use a plain name without punctuation.");
    }
    try {
      await then();
    } catch (reason) {
      setError(explain(reason, otherwise));
    } finally {
      setBusy(false);
    }
  }

  function go(event: FormEvent) {
    event.preventDefault();
    void save(() => {
      reload();
      next();
    }, "That didn’t work. Try again.");
  }

  return (
    <form onSubmit={go} className="flex flex-1 flex-col justify-between gap-8">
      <div className="flex flex-col gap-6">
        <h1 className={title}>What do they call you?</h1>
        <div className="flex flex-col gap-2">
          <label htmlFor="name" className={label}>
            Your name, as your family says it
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
            The call says it aloud. It sounds best in the letters of the call’s language:{" "}
            {me.call_languages.map((one, at) => (
              <Fragment key={one}>
                {at > 0 && ", "}
                <span lang={one}>{CALL_LANGUAGE[one].you}</span> for {CALL_LANGUAGE[one].name}
              </Fragment>
            ))}
            .
            {me.is_visitor && " A made-up name is fine."}
          </p>
        </div>
        {sound && (
          <audio controls autoPlay src={sound} className="w-full" aria-label="How a call opens" />
        )}
        <button
          type="button"
          disabled={busy || !name.trim()}
          className={secondary}
          onClick={() =>
            save(
              async () => setSound(await loadSound("/api/me/opening")),
              "The sound couldn’t be made just now. You can carry on without it.",
            )
          }
        >
          {busy ? "One moment…" : "Hear how it sounds"}
        </button>
        {error && (
          <p role="alert" className="text-xl text-danger">
            {error}
          </p>
        )}
      </div>
      <button type="submit" disabled={busy || !name.trim()} className={primary}>
        Next
      </button>
    </form>
  );
}

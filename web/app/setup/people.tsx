"use client";

import { useState } from "react";
import { AskFirst } from "@/components/ask-first";
import { api, explain, useLoad } from "@/lib/api";
import { capitalise, type Person } from "@/lib/people";
import { hint, primary, quiet, secondary, title } from "@/lib/ui";
import { PersonForm } from "../(app)/people/person-form";
import type { StepProps } from "./setup-screen";

export function People({ me, next }: StepProps) {
  const { data: people, reload } = useLoad<Person[]>("/api/people");
  const [adding, setAdding] = useState(false);
  const [asking, setAsking] = useState<number | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const real = people?.filter((one) => !one.is_practice) ?? [];
  const practice = people?.find((one) => one.is_practice);
  const ask = real.find((one) => one.id === asking);

  async function add(values: Record<string, unknown>) {
    setBusy(true);
    setError(null);
    try {
      const made = await api<Person>("/api/people", { method: "POST", json: values });
      setAdding(false);
      setAsking(made.id);
      reload();
    } catch (reason) {
      setError(
        explain(reason, "That didn’t save. Use a plain name without punctuation, then try again."),
      );
    } finally {
      setBusy(false);
    }
  }

  if (ask) {
    return (
      <div className="flex flex-1 flex-col gap-5">
        <h1 className={title}>Ask {ask.name} first</h1>
        <AskFirst
          person={ask}
          onDone={() => {
            setAsking(null);
            reload();
          }}
        />
        <button type="button" onClick={() => setAsking(null)} className={quiet}>
          I’ll ask them later
        </button>
      </div>
    );
  }
  if (adding) {
    return (
      <div className="flex flex-1 flex-col gap-6">
        <h1 className={title}>Add someone</h1>
        <PersonForm short busy={busy} submit="Add them" onSubmit={add} />
        {error && (
          <p role="alert" className="text-xl text-danger">
            {error}
          </p>
        )}
        <button type="button" onClick={() => setAdding(false)} className={quiet}>
          Cancel
        </button>
      </div>
    );
  }
  return (
    <>
      <div className="flex flex-1 flex-col gap-6">
        <h1 className={title}>Who do you want to talk to more?</h1>
        {real.length ? (
          <ul className="flex flex-col divide-y divide-foreground/10">
            {real.map((one) => (
              <li key={one.id} className="flex items-center justify-between gap-4 py-4">
                <div>
                  <p className="text-2xl font-semibold">{one.name}</p>
                  <p className={hint}>
                    {capitalise(one.relation)} · {one.consent_at ? "Said yes" : "Not asked yet"}
                  </p>
                </div>
                {!one.consent_at && (
                  <button type="button" onClick={() => setAsking(one.id)} className={quiet}>
                    Note their yes
                  </button>
                )}
              </li>
            ))}
          </ul>
        ) : (
          <p className="text-xl">
            Add one person to start with. You can’t call them from here until they’ve agreed.
          </p>
        )}
        {me.is_visitor && !real.length && (
          <p className={hint}>
            Just looking around? Skip this. You already have a practice person
            {practice && `, ${practice.name},`} to try calls with.
          </p>
        )}
        <button
          type="button"
          onClick={() => setAdding(true)}
          className={real.length ? secondary : primary}
        >
          {real.length ? "Add someone else" : "Add someone"}
        </button>
      </div>
      {real.length > 0 && (
        <button type="button" onClick={next} className={primary}>
          Next
        </button>
      )}
    </>
  );
}

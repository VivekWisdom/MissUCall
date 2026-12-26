"use client";

import { useState } from "react";
import { AskFirst } from "@/components/ask-first";
import { FromContacts } from "@/components/from-contacts";
import { useWords } from "@/components/screens";
import { api, explain, useLoad } from "@/lib/api";
import { type Person, relationName } from "@/lib/people";
import { hint, primary, quiet, secondary, title } from "@/lib/ui";
import { PersonForm } from "../(app)/people/person-form";
import type { StepProps } from "./setup-screen";

export function People({ me, next }: StepProps) {
  const words = useWords();
  const t = words.setupPeople;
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
      setError(explain(reason, words.nameDidntSave, words));
    } finally {
      setBusy(false);
    }
  }

  if (ask) {
    return (
      <div className="flex flex-1 flex-col gap-5">
        <h1 className={title}>{t.askFirst(ask.name)}</h1>
        <AskFirst
          person={ask}
          onDone={() => {
            setAsking(null);
            reload();
          }}
        />
        <button type="button" onClick={() => setAsking(null)} className={quiet}>
          {t.askLater}
        </button>
      </div>
    );
  }
  if (adding) {
    return (
      <div className="flex flex-1 flex-col gap-6">
        <h1 className={title}>{words.addSomeone}</h1>
        <PersonForm short busy={busy} submit={words.addThem} onSubmit={add} />
        {error && (
          <p role="alert" className="text-xl text-danger">
            {error}
          </p>
        )}
        <button type="button" onClick={() => setAdding(false)} className={quiet}>
          {words.cancel}
        </button>
      </div>
    );
  }
  return (
    <>
      <div className="flex flex-1 flex-col gap-6">
        <h1 className={title}>{t.title}</h1>
        {real.length ? (
          <ul className="flex flex-col divide-y divide-foreground/10">
            {real.map((one) => (
              <li key={one.id} className="flex items-center justify-between gap-4 py-4">
                <div>
                  <p className="text-2xl font-semibold">{one.name}</p>
                  <p className={hint}>
                    {t.standing(
                      relationName(one.relation, words),
                      one.consent_at ? t.saidYes : t.notAsked,
                    )}
                  </p>
                </div>
                {!one.consent_at && (
                  <button type="button" onClick={() => setAsking(one.id)} className={quiet}>
                    {words.today.noteTheirYes}
                  </button>
                )}
              </li>
            ))}
          </ul>
        ) : (
          <p className="text-xl">{t.start}</p>
        )}
        {me.is_visitor && !real.length && (
          <p className={hint}>
            {practice ? t.lookingAroundNamed(practice.name) : t.lookingAround}
          </p>
        )}
        <button
          type="button"
          onClick={() => setAdding(true)}
          className={real.length ? secondary : primary}
        >
          {real.length ? t.addElse : words.addSomeone}
        </button>
        <FromContacts onAdded={reload} />
      </div>
      {real.length > 0 && (
        <button type="button" onClick={next} className={primary}>
          {words.next}
        </button>
      )}
    </>
  );
}

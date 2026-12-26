"use client";

import { type FormEvent, useState } from "react";
import { Confirm } from "@/components/confirm";
import { useWords } from "@/components/screens";
import { UsualTimes } from "@/components/times-editor";
import { api, limitReached } from "@/lib/api";
import type { Person } from "@/lib/people";
import { INDIA, NO_TIMES, ownZone, problemWith, zoneName } from "@/lib/times";
import { card, chip, field, heading, hint, label, primary, quiet, secondary } from "@/lib/ui";
import { type Caller, type Circle, type Kind, MOST_CALLERS, MOST_FRIENDS } from "@/lib/week";

const KINDS: Kind[] = ["family", "friends"];

type Props = {
  circle?: Circle;
  people: Person[];
  onDone: () => void;
  onCancel?: () => void;
};

export function CircleForm({ circle, people, onDone, onCancel }: Props) {
  const words = useWords();
  const t = words.family;
  const [kind, setKind] = useState<Kind>(circle?.kind ?? "family");
  const [name, setName] = useState(circle?.name ?? "");
  const [free, setFree] = useState(circle?.free ?? []);
  const [callers, setCallers] = useState<Caller[]>(circle?.callers ?? []);
  const [chosen, setChosen] = useState(circle?.people ?? []);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  function change(at: number, to?: Caller) {
    const list = [...callers];
    list.splice(at, 1, ...(to ? [to] : []));
    setCallers(list);
  }

  async function run(request: () => Promise<unknown>) {
    setBusy(true);
    setError(null);
    try {
      await request();
      onDone();
    } catch (reason) {
      setError(limitReached(reason, words) ?? words.didntSave);
    } finally {
      setBusy(false);
    }
  }

  function save(event: FormEvent) {
    event.preventDefault();
    const usual = [free, ...callers.map((one) => one.free)].flat();
    const problem = problemWith({ ...NO_TIMES, usual }, words, true);
    if (problem) return setError(problem);
    const friends = kind === "friends" && chosen.filter((id) => people.some((one) => one.id === id));
    const json = { name, timezone: ownZone(), free, callers, people: friends || [] };
    void run(() =>
      circle
        ? api(`/api/circles/${circle.id}`, { method: "PUT", json })
        : api("/api/circles", { method: "POST", json: { ...json, kind } }),
    );
  }

  return (
    <>
      <form onSubmit={save} className="flex flex-col gap-6">
        {!circle && (
          <fieldset className="flex flex-col gap-3">
            <legend className={`${label} mb-2`}>{t.which}</legend>
            <div className="flex flex-wrap gap-3">
              {KINDS.map((one) => (
                <label key={one} className={chip}>
                  <input
                    type="radio"
                    name="kind"
                    className="sr-only"
                    checked={kind === one}
                    onChange={() => setKind(one)}
                  />
                  {t[one]}
                </label>
              ))}
            </div>
          </fieldset>
        )}
        <label className="flex flex-col gap-2">
          <span className={label}>{t.circleName}</span>
          <input
            required
            maxLength={40}
            autoComplete="off"
            value={name}
            onChange={(event) => setName(event.target.value)}
            className={field}
          />
          <span className={hint}>{t.onlyYou}</span>
        </label>

        {kind === "friends" && (
          <fieldset className="flex flex-col gap-3">
            <legend className={`${label} mb-2`}>{t.whichFriends}</legend>
            {people.map((one) => (
              <label key={one.id} className="flex min-h-12 items-center gap-4 text-xl">
                <input
                  type="checkbox"
                  className="size-6 shrink-0 accent-accent"
                  checked={chosen.includes(one.id)}
                  disabled={!chosen.includes(one.id) && chosen.length >= MOST_FRIENDS}
                  onChange={(event) =>
                    setChosen(
                      event.target.checked
                        ? [...chosen, one.id]
                        : chosen.filter((id) => id !== one.id),
                    )
                  }
                />
                {one.name}
              </label>
            ))}
          </fieldset>
        )}

        <section className="flex flex-col gap-3">
          <h2 className={heading}>{t.mine}</h2>
          <UsualTimes anyHour value={free} onChange={setFree} />
          <p className={hint}>{t.noTimes}</p>
        </section>

        <section className="flex flex-col gap-4">
          <h2 className={heading}>{t.callers}</h2>
          <p className={hint}>{t.callersHint}</p>
          {callers.map((one, at) => (
            <div key={at} className={`${card} flex flex-col gap-4`}>
              <label className="flex flex-col gap-2">
                <span className={label}>{t.caller}</span>
                <input
                  required
                  maxLength={40}
                  autoComplete="off"
                  value={one.name}
                  onChange={(event) => change(at, { ...one, name: event.target.value })}
                  className={field}
                />
              </label>
              <Zone value={one.timezone} onChange={(timezone) => change(at, { ...one, timezone })} />
              <div className="flex flex-col gap-3">
                <p className={label}>{t.theirs}</p>
                <UsualTimes
                  anyHour
                  value={one.free}
                  onChange={(times) => change(at, { ...one, free: times })}
                />
              </div>
              <button type="button" className={quiet} onClick={() => change(at)}>
                {t.removeCaller}
              </button>
            </div>
          ))}
          {callers.length < MOST_CALLERS && (
            <button
              type="button"
              className={secondary}
              onClick={() => setCallers([...callers, { name: "", timezone: ownZone(), free: [] }])}
            >
              {t.addCaller}
            </button>
          )}
        </section>

        {error && (
          <p role="alert" className="text-xl text-danger">
            {error}
          </p>
        )}
        <button type="submit" disabled={busy} className={primary}>
          {words.save}
        </button>
        {onCancel && (
          <button type="button" disabled={busy} className={quiet} onClick={onCancel}>
            {words.cancel}
          </button>
        )}
      </form>
      {circle && (
        <Confirm
          ask={t.deleteCircle}
          warning={t.deleteWarning}
          confirm={t.deleteCircle}
          busy={busy}
          onConfirm={() => run(() => api(`/api/circles/${circle.id}`, { method: "DELETE" }))}
        />
      )}
    </>
  );
}

/** Where they live, so that "after 7" means their own evening. */
function Zone({ value, onChange }: { value: string; onChange: (zone: string) => void }) {
  const t = useWords().personForm;
  const likely = [...new Set([value, INDIA, ownZone()])];
  const all = [...new Set(Intl.supportedValuesOf("timeZone").map(zoneName))];
  const option = (zone: string) => (
    <option key={zone} value={zone}>
      {zone.replaceAll("_", " ")}
    </option>
  );
  return (
    <label className="flex flex-col gap-2">
      <span className={label}>{t.zone}</span>
      <select value={value} onChange={(event) => onChange(event.target.value)} className={field}>
        <optgroup label={t.likely}>{likely.map(option)}</optgroup>
        <optgroup label={t.allZones}>
          {all.filter((zone) => !likely.includes(zone)).map(option)}
        </optgroup>
      </select>
    </label>
  );
}

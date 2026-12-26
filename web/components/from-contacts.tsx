"use client";

import { useEffect, useRef, useState, useSyncExternalStore } from "react";
import { zoneText } from "@/app/(app)/people/person-form";
import { api, explain, useLoad } from "@/lib/api";
import { canPickContacts, pickContacts } from "@/lib/contacts";
import {
  AGE_GROUPS,
  likelyCallLanguage,
  type Me,
  type Person,
  RELATIONS,
  relationName,
} from "@/lib/people";
import type { Picked } from "@/lib/phone-app";
import { INDIA, ownZone, zoneName } from "@/lib/times";
import { heading, hint, primary, quiet, secondary } from "@/lib/ui";
import { Choice } from "./choice";
import { useWords } from "./screens";

const never = () => () => {};

/** What contacts don't hold, and nobody may guess: it decides hours, chat and mood notes. */
type Details = { relation: string; age_group: string; timezone: string };
const UNKNOWN: Details = { relation: "", age_group: "", timezone: "" };
type Row = Picked & Details & { ticked: boolean };

/**
 * Adding people from the phone's contacts, where the phone offers a picker. Nothing is ticked, and
 * nothing leaves this page, before the user chooses. Adding someone is never their consent.
 */
export function FromContacts({ onAdded }: { onAdded: (people: Person[]) => void }) {
  const words = useWords();
  const t = words.account;
  const offered = useSyncExternalStore(never, canPickContacts, () => false);
  const [rows, setRows] = useState<Row[]>([]);
  const [busy, setBusy] = useState(false);
  const [failed, setFailed] = useState<unknown>(null);
  const stop = useRef(() => {});
  const { data: me } = useLoad<Me>("/api/me");
  useEffect(() => () => stop.current(), []);
  if (!offered) return null;

  function pick() {
    stop.current();
    stop.current = pickContacts((people) =>
      setRows(people.map((one) => ({ ...one, ...UNKNOWN, ticked: false }))),
    );
  }

  const change = (at: number, values: Partial<Row>) =>
    setRows(rows.map((row, one) => (one === at ? { ...row, ...values } : row)));
  const chosen = rows.filter((row) => row.ticked);

  async function add(event: React.FormEvent) {
    event.preventDefault();
    setBusy(true);
    setFailed(null);
    const added: Person[] = [];
    let left = rows;
    try {
      for (const row of chosen) {
        const { name, relation, age_group, timezone } = row;
        const json = { name, relation, age_group, timezone, language: likelyCallLanguage(me ?? undefined) };
        added.push(await api<Person>("/api/people", { method: "POST", json }));
        left = left.filter((one) => one !== row); // so that trying again adds nobody twice
      }
      setRows([]);
      onAdded(added);
    } catch (reason) {
      setRows(left);
      setFailed(reason);
    } finally {
      setBusy(false);
    }
  }

  if (!rows.length) {
    return (
      <button type="button" onClick={pick} className={secondary}>
        {t.contacts}
      </button>
    );
  }
  return (
    <form onSubmit={add} className="flex flex-col gap-5">
      <h2 className={heading}>{t.tick}</h2>
      <p className={hint}>{t.tickAbout}</p>
      <ul className="flex flex-col divide-y divide-foreground/10">
        {rows.map((row, at) => (
          <li key={`${row.name} ${row.phone}`} className="flex flex-col gap-4 py-4">
            <label className="flex min-h-12 cursor-pointer items-center gap-4 text-xl">
              <input
                type="checkbox"
                checked={row.ticked}
                onChange={(event) => change(at, { ticked: event.target.checked })}
                className="size-7 shrink-0 accent-accent"
              />
              <span className="min-w-0 wrap-anywhere">
                <span className="font-semibold">{row.name}</span>
                <span className={`block ${hint}`}>{row.phone}</span>
              </span>
            </label>
            {row.ticked && <About row={row} onChange={(values) => change(at, values)} />}
          </li>
        ))}
      </ul>
      {failed !== null && (
        <p role="alert" className="text-xl text-danger">
          {explain(failed, words.nameDidntSave, words)}
        </p>
      )}
      <button type="submit" disabled={busy || !chosen.length} className={primary}>
        {busy ? words.oneMoment : words.addThem}
      </button>
      <button type="button" disabled={busy} onClick={() => setRows([])} className={quiet}>
        {words.cancel}
      </button>
    </form>
  );
}

function About({ row, onChange }: { row: Row; onChange: (values: Partial<Row>) => void }) {
  const words = useWords();
  const t = words.personForm;
  const mine = ownZone();
  const zones = [...new Set([mine, INDIA, ...Intl.supportedValuesOf("timeZone").map(zoneName)])];
  return (
    <>
      <Choice
        name={t.relation}
        value={row.relation}
        onChange={(relation) => onChange({ relation })}
      >
        {RELATIONS.map((one) => (
          <option key={one} value={one}>
            {relationName(one, words)}
          </option>
        ))}
      </Choice>
      <Choice name={t.age} value={row.age_group} onChange={(age_group) => onChange({ age_group })}>
        {AGE_GROUPS.map((group) => (
          <option key={group} value={group}>
            {t.ages[group]}
          </option>
        ))}
      </Choice>
      <Choice name={t.zone} value={row.timezone} onChange={(timezone) => onChange({ timezone })}>
        {zones.map((one) => (
          <option key={one} value={one}>
            {one === mine || one === INDIA ? zoneText(one, mine, t) : one.replaceAll("_", " ")}
          </option>
        ))}
      </Choice>
    </>
  );
}

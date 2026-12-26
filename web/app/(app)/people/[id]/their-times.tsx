"use client";

import { type FormEvent, useState } from "react";
import { Fold } from "@/components/fold";
import { useWords } from "@/components/screens";
import { TimesEditor } from "@/components/times-editor";
import type { Person } from "@/lib/people";
import {
  clockIn,
  dateText,
  daysText,
  forYou,
  fromTo,
  nextDate,
  problemWith,
  sameClock,
  type Times,
} from "@/lib/times";
import { hint, primary, quiet, secondary } from "@/lib/ui";

/** A time from their last call. The user decides whether it goes in. */
export type BetterTime = { once: Times["once"][number]; said: string | null };

type Props = {
  person: Person;
  better: BetterTime | null;
  busy: boolean;
  onSave: (times: Times, then?: () => void) => void;
};

function Line({ text, mine }: { text: string; mine?: string | null }) {
  return (
    <li className="text-xl">
      {text}
      {mine && <span className={`block ${hint}`}>{mine}</span>}
    </li>
  );
}

export function TheirTimes({ person, better, busy, onSave }: Props) {
  const words = useWords();
  const t = words.theirTimes;
  const [editing, setEditing] = useState<Times | null>(null);
  const [checked, setChecked] = useState(false);
  const problem = checked && editing && problemWith(editing, words);
  const { availability: times, timezone: zone } = person;
  const empty = !times.usual.length && !times.once.length && !times.away.length;

  const said = (once: BetterTime["once"]) =>
    [dateText(once.date, words), fromTo(once, words)] as const;

  function save(event: FormEvent) {
    event.preventDefault();
    if (!editing) return;
    setChecked(true);
    if (!problemWith(editing, words)) onSave(editing, () => setEditing(null));
  }

  return (
    // A time heard on their last call waits for a yes or no, so it shows.
    <Fold title={t.title} open={Boolean(better)}>
      {!sameClock(zone) && <p className={hint}>{t.clockThere(clockIn(zone, undefined, words))}</p>}
      {editing ? (
        <form onSubmit={save} className="flex flex-col gap-6">
          <TimesEditor
            value={editing}
            onChange={(changed) => {
              setEditing(changed);
              setChecked(false);
            }}
            zone={zone}
          />
          {problem && (
            <p role="alert" className="text-xl text-danger">
              {problem}
            </p>
          )}
          <button type="submit" disabled={busy} className={primary}>
            {t.save}
          </button>
          <button type="button" onClick={() => setEditing(null)} className={quiet}>
            {words.cancel}
          </button>
        </form>
      ) : (
        <>
          {empty ? (
            <p className="text-xl">{t.empty}</p>
          ) : (
            <ul className="flex flex-col gap-3">
              {times.usual.map((time, at) => (
                <Line
                  key={at}
                  text={t.usual(daysText(time.days, words), fromTo(time, words))}
                  mine={forYou(nextDate(time.days, zone), time, zone, words)}
                />
              ))}
              {times.once.map((time, at) => (
                <Line
                  key={at}
                  text={t.once(dateText(time.date, words), fromTo(time, words))}
                  mine={forYou(time.date, time, zone, words)}
                />
              ))}
              {times.away.map(({ from, to }, at) => (
                <Line
                  key={at}
                  text={
                    from === to
                      ? t.awayOn(dateText(from, words))
                      : t.away(dateText(from, words), dateText(to, words))
                  }
                />
              ))}
            </ul>
          )}
          {better && (
            <div className="flex flex-col gap-3 border-l-4 border-accent py-1 pl-4">
              <p className="text-xl">
                {better.said
                  ? t.theySaid(better.said, ...said(better.once))
                  : t.ourGuess(...said(better.once))}
              </p>
              <p className={hint}>{forYou(better.once.date, better.once, zone, words)}</p>
              <button
                type="button"
                disabled={busy}
                className={secondary}
                onClick={() => onSave({ ...times, once: [...times.once, better.once] })}
              >
                {t.addThis}
              </button>
            </div>
          )}
          <button
            type="button"
            className={secondary}
            onClick={() => {
              setChecked(false);
              setEditing(times);
            }}
          >
            {empty ? t.add : t.change}
          </button>
        </>
      )}
    </Fold>
  );
}

"use client";

import { type FormEvent, useState } from "react";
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
import { heading, hint, primary, quiet, secondary } from "@/lib/ui";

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
  const [editing, setEditing] = useState<Times | null>(null);
  const [problem, setProblem] = useState<string | null>(null);
  const { availability: times, timezone: zone } = person;
  const empty = !times.usual.length && !times.once.length && !times.away.length;

  function save(event: FormEvent) {
    event.preventDefault();
    if (!editing) return;
    const found = problemWith(editing);
    setProblem(found);
    if (!found) onSave(editing, () => setEditing(null));
  }

  return (
    <section className="flex flex-col gap-4">
      <h2 className={heading}>When suits them</h2>
      {!sameClock(zone) && <p className={hint}>It’s {clockIn(zone)} where they live.</p>}
      {editing ? (
        <form onSubmit={save} className="flex flex-col gap-6">
          <TimesEditor
            value={editing}
            onChange={(changed) => {
              setEditing(changed);
              setProblem(null);
            }}
            zone={zone}
          />
          {problem && (
            <p role="alert" className="text-xl text-danger">
              {problem}
            </p>
          )}
          <button type="submit" disabled={busy} className={primary}>
            Save their times
          </button>
          <button type="button" onClick={() => setEditing(null)} className={quiet}>
            Cancel
          </button>
        </form>
      ) : (
        <>
          {empty ? (
            <p className="text-xl">
              You haven’t said yet, so the app doesn’t know. Ask them, then add their times.
            </p>
          ) : (
            <ul className="flex flex-col gap-3">
              {times.usual.map((time, at) => (
                <Line
                  key={at}
                  text={`${daysText(time.days)}, ${fromTo(time)}`}
                  mine={forYou(nextDate(time.days, zone), time, zone)}
                />
              ))}
              {times.once.map((time, at) => (
                <Line
                  key={at}
                  text={`Just once: ${dateText(time.date)}, ${fromTo(time)}`}
                  mine={forYou(time.date, time, zone)}
                />
              ))}
              {times.away.map(({ from, to }, at) => (
                <Line
                  key={at}
                  text={`Not ${from === to ? `on ${dateText(from)}` : `from ${dateText(from)} to ${dateText(to)}`}`}
                />
              ))}
            </ul>
          )}
          {better && (
            <div className="flex flex-col gap-3 border-l-4 border-accent py-1 pl-4">
              <p className="text-xl">
                {better.said
                  ? `They were busy, and said: “${better.said}”. The app takes that as `
                  : "After their last chat with Meera, the app’s guess at a good time is "}
                {dateText(better.once.date)}, {fromTo(better.once)}.
              </p>
              <p className={hint}>{forYou(better.once.date, better.once, zone)}</p>
              <button
                type="button"
                disabled={busy}
                className={secondary}
                onClick={() => onSave({ ...times, once: [...times.once, better.once] })}
              >
                Add this time
              </button>
            </div>
          )}
          <button
            type="button"
            className={secondary}
            onClick={() => {
              setProblem(null);
              setEditing(times);
            }}
          >
            {empty ? "Add their times" : "Change their times"}
          </button>
        </>
      )}
    </section>
  );
}

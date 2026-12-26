"use client";

import Link from "next/link";
import { useState } from "react";
import { LoadFailed } from "@/components/load-failed";
import { Loading } from "@/components/loading";
import { Record } from "@/components/record";
import { useWords } from "@/components/screens";
import { api, useLoad } from "@/lib/api";
import {
  type Calendar,
  daysOf,
  type Draft,
  dayHeading,
  EMPTY,
  type Entry,
  isOn,
  whenText,
} from "@/lib/calendar";
import type { Person } from "@/lib/people";
import { dateIn, ownZone } from "@/lib/times";
import { heading, hint, quiet, secondary } from "@/lib/ui";
import { MonthGrid } from "./month-grid";
import { ReminderForm } from "./reminder-form";
import { ThisMonth } from "./this-month";

type Heard = Omit<Draft, "id"> & { said: string };

export function CalendarScreen() {
  const words = useWords();
  const t = words.calendar;
  const zone = encodeURIComponent(ownZone());
  const { data, failed, reload } = useLoad<Calendar>(`/api/calendar?timezone=${zone}`);
  const { data: people, failed: noPeople, reload: again } = useLoad<Person[]>("/api/people");
  const [draft, setDraft] = useState<Draft | null>(null);
  const [chosen, setDay] = useState<string | null>(null);

  if (!data || !people) {
    const error = failed ?? noPeople;
    if (!error) return <Loading />;
    return (
      <LoadFailed
        error={error}
        onRetry={() => {
          reload();
          again();
        }}
      />
    );
  }

  function close(savedOn?: string) {
    if (savedOn) setDay(savedOn);
    setDraft(null);
    reload();
  }

  if (draft) {
    return (
      <ReminderForm
        draft={draft}
        people={people.filter((person) => !person.stopped)}
        onDone={close}
        onCancel={() => setDraft(null)}
      />
    );
  }

  // Read only once there is something to show: the page is built ahead, on no particular day.
  const today = dateIn(ownZone());
  const day = chosen ?? today;
  const { ahead, talked } = data;
  const planned = (date: string) => ahead.filter((entry) => isOn(entry, date));
  const talks = (date: string) => talked.filter((talk) => talk.date === date);

  function marks(date: string) {
    const here = planned(date);
    const before = talks(date);
    return {
      reminder: here.some((entry) => entry.reminder),
      suggested: here.some((entry) => !entry.reminder),
      talked: before.length > 0,
      names: [...new Set([...here, ...before].map((one) => one.name))],
    };
  }

  /** Swiping to a month opens today, the first day with something on it, or the first of all. */
  function openMonth(month: string) {
    const dates = daysOf(month).filter((date) => date !== null);
    const first = dates.find((date) => planned(date).length || talks(date).length);
    setDay(dates.includes(today) ? today : (first ?? dates[0]));
  }

  const [entries, before] = [planned(day), talks(day)];
  return (
    <>
      <MonthGrid day={day} today={today} marks={marks} onDay={setDay} onMonth={openMonth} />

      <section className="flex flex-col gap-1">
        <header className="flex items-center justify-between gap-4">
          <h2 className={heading}>{dayHeading(day, words)}</h2>
          {day !== today && (
            <button type="button" onClick={() => setDay(today)} className={quiet}>
              {words.nav.today}
            </button>
          )}
        </header>
        {!entries.length && !before.length && <p className="text-xl">{t.empty}</p>}
        <ul className="flex flex-col divide-y divide-foreground/10">
          {before.map((talk) => (
            <li key={`talked-${talk.person_id}`} className="py-3 text-xl">
              <Link
                href={`/people/${talk.person_id}`}
                className="font-semibold underline-offset-4 hover:underline"
              >
                {talk.name}
              </Link>
              <span className="text-muted"> · {t.talked}</span>
            </li>
          ))}
          {entries.map((entry) => (
            <li key={`${entry.kind}-${entry.reminder?.id ?? entry.person_id}`} className="py-3">
              <Planned entry={entry} day={day} onChange={setDraft} onDone={reload} />
            </li>
          ))}
        </ul>
      </section>

      <section className="flex flex-col gap-3">
        <Record
          atOnce
          seconds={28}
          start={t.say}
          save={words.save}
          saving={t.writing}
          onSave={async (clip) => {
            const path = `/api/reminders/hear?timezone=${zone}`;
            setDraft(await api<Heard>(path, { method: "POST", body: clip }));
          }}
        />
        <p className={hint}>
          {t.example} {t.notKept}
        </p>
        <button
          type="button"
          onClick={() => setDraft({ ...EMPTY, date: day < today ? null : day })}
          className={secondary}
        >
          {t.type}
        </button>
        <p className={hint}>{t.never}</p>
      </section>

      <ThisMonth />
    </>
  );
}

type PlannedProps = {
  entry: Entry;
  day: string; // the one that is open. A repeated reminder shows on several
  onChange: (draft: Draft) => void;
  onDone: () => void;
};

function Planned({ entry, day, onChange, onDone }: PlannedProps) {
  const words = useWords();
  const t = words.calendar;
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(false);
  const { reminder, person_id, date, time } = entry;
  const when = whenText(entry, words);

  async function talked() {
    setBusy(true);
    setError(false);
    try {
      await api(`/api/people/${person_id}/talked`, { method: "POST" });
      onDone();
    } catch {
      setError(true);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="flex flex-col gap-1">
      <p className="text-xl">
        <Link
          href={`/people/${person_id}`}
          className="font-semibold underline-offset-4 hover:underline"
        >
          {entry.name}
        </Link>
        {when && <span className="text-muted"> · {when}</span>}
      </p>
      {reminder?.note && <p className="text-xl">{reminder.note}</p>}
      {!reminder && (
        <p className={hint}>{entry.kind === "asked" ? t.asked : t.suggested}</p>
      )}
      {entry.outside_hours && <p className={hint}>{t.outside}</p>}
      {error && (
        <p role="alert" className="text-xl text-danger">
          {words.didntSave}
        </p>
      )}
      <div className="flex flex-wrap gap-x-5">
        {reminder ? (
          <>
            {day === dateIn(ownZone()) && (
              <button type="button" onClick={talked} disabled={busy} className={quiet}>
                {words.person.talkedToday}
              </button>
            )}
            <button
              type="button"
              className={quiet}
              onClick={() =>
                onChange({
                  id: reminder.id,
                  person_id,
                  // A repeated one keeps its first day unless that has passed.
                  date: reminder.starts < date ? date : reminder.starts,
                  time,
                  note: reminder.note,
                  repeat: reminder.repeat,
                })
              }
            >
              {t.change}
            </button>
            <a
              href={`/api/reminders/${reminder.id}/file`}
              className={`${quiet} flex items-center`}
            >
              {t.toPhone}
            </a>
          </>
        ) : (
          <button
            type="button"
            className={quiet}
            onClick={() => onChange({ ...EMPTY, person_id, date, time })}
          >
            {t.remind}
          </button>
        )}
      </div>
    </div>
  );
}

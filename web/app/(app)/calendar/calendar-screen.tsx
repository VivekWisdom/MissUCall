"use client";

import Link from "next/link";
import { useState } from "react";
import { LoadFailed } from "@/components/load-failed";
import { Loading } from "@/components/loading";
import { Record } from "@/components/record";
import { useWords } from "@/components/screens";
import { api, useLoad } from "@/lib/api";
import { type Draft, dayHeading, EMPTY, type Entry, whenText } from "@/lib/calendar";
import type { Person } from "@/lib/people";
import { dateIn, ownZone } from "@/lib/times";
import { heading, hint, quiet, secondary, title } from "@/lib/ui";
import { ReminderForm } from "./reminder-form";
import { ThisMonth } from "./this-month";

type Heard = Omit<Draft, "id"> & { said: string };

export function CalendarScreen() {
  const words = useWords();
  const t = words.calendar;
  const zone = encodeURIComponent(ownZone());
  const { data: entries, failed, reload } = useLoad<Entry[]>(`/api/calendar?timezone=${zone}`);
  const { data: people, failed: noPeople, reload: again } = useLoad<Person[]>("/api/people");
  const [draft, setDraft] = useState<Draft | null>(null);

  if (!entries || !people) {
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

  function close() {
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

  const days = [...new Set(entries.map((entry) => entry.date))];
  return (
    <>
      <h1 className={title}>{t.title}</h1>
      <section className="flex flex-col gap-3">
        <p className={hint}>{t.example}</p>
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
        <p className={hint}>{t.notKept}</p>
        <button type="button" onClick={() => setDraft(EMPTY)} className={secondary}>
          {t.type}
        </button>
      </section>

      {!days.length && <p className="text-xl">{t.empty}</p>}
      {days.map((day) => (
        <section key={day} className="flex flex-col gap-1">
          <h2 className={heading}>{dayHeading(day, words)}</h2>
          <ul className="flex flex-col divide-y divide-foreground/10">
            {entries
              .filter((entry) => entry.date === day)
              .map((entry) => (
                <li key={`${entry.kind}-${entry.reminder?.id ?? entry.person_id}`} className="py-3">
                  <Planned entry={entry} onChange={setDraft} onDone={reload} />
                </li>
              ))}
          </ul>
        </section>
      ))}
      <p className={hint}>{t.never}</p>

      <ThisMonth />
    </>
  );
}

type PlannedProps = { entry: Entry; onChange: (draft: Draft) => void; onDone: () => void };

function Planned({ entry, onChange, onDone }: PlannedProps) {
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
            {date === dateIn(ownZone()) && (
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

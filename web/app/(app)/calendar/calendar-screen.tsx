"use client";

import Link from "next/link";
import { useState } from "react";
import { Fold } from "@/components/fold";
import { LetterFromHome } from "@/components/letter-from-home";
import { LoadFailed } from "@/components/load-failed";
import { Loading } from "@/components/loading";
import { Record } from "@/components/record";
import { useWords } from "@/components/screens";
import { api, useLoad } from "@/lib/api";
import { type Calendar, type Draft, dayHeading, EMPTY, isOn, toShow } from "@/lib/calendar";
import type { Person } from "@/lib/people";
import { dateIn, ownZone } from "@/lib/times";
import { heading, hint, primary, quiet, secondary } from "@/lib/ui";
import { PlannedCard, Suggested, TalkedCard, TheirCard } from "./cards";
import { Days } from "./days";
import { ReminderForm } from "./reminder-form";
import { ThisMonth } from "./this-month";

type Heard = Omit<Draft, "id"> & { said: string };

const SUGGESTED = 3; // good days to come

type Props = {
  openOn: string | null;
  /** How many calls a plan has just put here. */
  added: { yours: number; others: number };
};

export function CalendarScreen({ openOn, added }: Props) {
  const words = useWords();
  const t = words.calendar;
  const zone = encodeURIComponent(ownZone());
  const { data, failed, reload } = useLoad<Calendar>(`/api/calendar?timezone=${zone}`);
  const { data: people, failed: noPeople, reload: again } = useLoad<Person[]>("/api/people");
  const [draft, setDraft] = useState<Draft | null>(null);
  const [chosen, setDay] = useState(openOn);
  const [letters, setLetters] = useState(0);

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

  function refresh() {
    reload();
    again(); // when they last talked
  }

  function close(savedOn?: string) {
    if (savedOn) setDay(savedOn);
    setDraft(null);
    refresh();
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
  const { talked } = data;
  const ahead = toShow(data);
  const planned = (date: string) => ahead.filter((entry) => isOn(entry, date));
  const talks = (date: string) => talked.filter((talk) => talk.date === date);
  const theirs = (date: string) => data?.planned.filter((call) => call.date === date) ?? [];

  function marks(date: string) {
    const here = planned(date);
    const before = talks(date);
    const calls = theirs(date);
    return {
      reminder: here.some((entry) => entry.reminder),
      suggested: here.some((entry) => !entry.reminder),
      talked: before.length > 0,
      others: calls.length > 0,
      names: [
        ...new Set([...here, ...before].map((one) => one.name)),
        ...calls.map((one) => words.family.theyCall(one.caller_name, one.name)),
      ],
    };
  }

  const [entries, before, calls] = [planned(day), talks(day), theirs(day)];
  const later = ahead.filter((entry) => !entry.reminder && !entries.includes(entry));
  return (
    <>
      {added.yours + added.others > 0 && (
        <p role="status" className="text-xl">
          {words.family.added(added.yours, added.others)}
        </p>
      )}
      <Days day={day} today={today} marks={marks} onDay={setDay} />

      <section className="flex flex-col gap-3">
        <header className="flex items-center justify-between gap-4">
          <h2 className={heading}>{dayHeading(day, words)}</h2>
          {day !== today && (
            <button type="button" onClick={() => setDay(today)} className={quiet}>
              {words.nav.today}
            </button>
          )}
        </header>
        {!entries.length && !before.length && !calls.length && <p className="text-xl">{t.empty}</p>}
        <ul className="flex flex-col gap-3">
          {entries.map((entry) => (
            <li key={`${entry.kind}-${entry.reminder?.id ?? entry.person_id}`}>
              <PlannedCard
                entry={entry}
                isToday={day === today}
                onChange={setDraft}
                onDone={refresh}
              />
            </li>
          ))}
          {calls.map((call) => (
            <li key={`theirs-${call.circle_id}-${call.person_id}-${call.their_day}`}>
              <TheirCard call={call} onGone={refresh} />
            </li>
          ))}
          {before.map((talk) => (
            <li key={`talked-${talk.person_id}`}>
              <TalkedCard talk={talk} />
            </li>
          ))}
        </ul>
      </section>

      {/* One button, by voice or by hand. */}
      <details className="group">
        <summary
          className={`${primary} cursor-pointer list-none [&::-webkit-details-marker]:hidden`}
        >
          {words.declutter.add}
        </summary>
        <div className="flex flex-col gap-3 pt-3">
          <Record
            atOnce
            calm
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
        </div>
      </details>

      {later.length > 0 && (
        <section className="flex flex-col gap-3">
          <h2 className={heading}>{t.suggestions}</h2>
          <Suggested entries={later.slice(0, SUGGESTED)} people={people} onChange={setDraft} />
        </section>
      )}

      <div>
        <Fold title={words.family.weekTitle}>
          <p className="text-xl">{words.family.weekAbout}</p>
          <Link href="/calendar/week" className={secondary}>
            {words.family.makePlan}
          </Link>
        </Fold>
        <Fold title={words.letter.title}>
          <LetterFromHome bare people={people} onKept={() => setLetters(letters + 1)} />
        </Fold>
        <Fold title={words.month.title}>
          <ThisMonth key={letters} />
        </Fold>
      </div>
    </>
  );
}

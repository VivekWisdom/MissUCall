"use client";

import Link from "next/link";
import { useState } from "react";
import { Avatar } from "@/components/avatar";
import { useWords } from "@/components/screens";
import { api } from "@/lib/api";
import {
  type Draft,
  dayHeading,
  EMPTY,
  type Entry,
  type Planned,
  type Talked,
  whenText,
} from "@/lib/calendar";
import { lastTalked, type Person } from "@/lib/people";
import { clockText } from "@/lib/times";
import { hint, quiet } from "@/lib/ui";
import { questions } from "@/lib/week";

const card = "rounded-3xl bg-white px-4 py-3 shadow-sm shadow-foreground/10";
const outline =
  "focus-visible:outline-4 focus-visible:outline-offset-2 focus-visible:outline-foreground";

function Name({ id, name }: { id: number; name: string }) {
  return (
    <Link
      href={`/people/${id}`}
      className={`block truncate text-xl font-semibold underline-offset-4 hover:underline ${outline}`}
    >
      {name}
    </Link>
  );
}

/** Opens the usual page for a call, which still decides whether they may be rung. */
function CallLink({ id, name }: { id: number; name: string }) {
  const words = useWords();
  return (
    <Link
      href={`/ring?person=${id}`}
      aria-label={words.ring.call(name)}
      className={`flex min-h-12 shrink-0 items-center gap-2 rounded-full bg-accent px-4 text-lg font-semibold text-white ${outline}`}
    >
      <svg viewBox="0 0 24 24" aria-hidden className="size-5 fill-none stroke-current stroke-2">
        <path
          d="M5 3h4l2 5-2.5 1.5a11 11 0 0 0 6 6L16 13l5 2v4a2 2 0 0 1-2 2A16 16 0 0 1 3 5a2 2 0 0 1 2-2Z"
          strokeLinejoin="round"
        />
      </svg>
      {words.calendar.call}
    </Link>
  );
}

function Tick() {
  return (
    <svg viewBox="0 0 24 24" aria-hidden className="size-6 fill-none stroke-current stroke-3">
      <polyline points="5 13 10 18 19 7" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

export function TalkedCard({ talk }: { talk: Talked }) {
  const words = useWords();
  return (
    <div className={`${card} flex items-center gap-3`}>
      <Avatar id={talk.person_id} name={talk.name} />
      <div className="min-w-0 flex-1">
        <Name id={talk.person_id} name={talk.name} />
        <p className={hint}>{words.calendar.talked}</p>
      </div>
      <span className="flex size-12 items-center justify-center rounded-full bg-accent/15 text-accent">
        <Tick />
      </span>
    </div>
  );
}

/** Someone else's turn, from a week plan. Lighter, and with nothing to press but its removal:
 * whether they called is not for us to say. */
export function TheirCard({ call, onGone }: { call: Planned; onGone: () => void }) {
  const words = useWords();
  const t = words.family;
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(false);
  const title = t.theyCall(call.caller_name, call.name);
  const there = call.time_there && t.there(clockText(call.time_there, words), call.name);
  const question = questions(words)[call.ask];

  async function remove() {
    setBusy(true);
    setError(false);
    try {
      const path = `/api/circles/${call.circle_id}/plan/calls/${call.person_id}/${call.their_day}`;
      await api(path, { method: "DELETE" });
      onGone();
    } catch {
      setError(true);
      setBusy(false);
    }
  }

  return (
    <div className="flex flex-col rounded-3xl border-2 border-foreground/10 px-4 py-3">
      <p className="text-xl wrap-anywhere">{title}</p>
      <p className={hint}>
        {call.time ? [clockText(call.time, words), there].filter(Boolean).join(" · ") : t.askTime}
      </p>
      {question && <p className={hint}>{t.ask(question)}</p>}
      {error && (
        <p role="alert" className="text-xl text-danger">
          {words.didntSave}
        </p>
      )}
      <button
        type="button"
        aria-label={`${title}. ${t.removeCall}`}
        disabled={busy}
        onClick={remove}
        className={`${quiet} self-start`}
      >
        {t.removeCall}
      </button>
    </div>
  );
}

type PlannedProps = {
  entry: Entry;
  isToday: boolean;
  onChange: (draft: Draft) => void;
  onDone: () => void;
};

/** Someone to call on the day that is open. */
export function PlannedCard({ entry, isToday, onChange, onDone }: PlannedProps) {
  const words = useWords();
  const t = words.calendar;
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(false);
  const { reminder, person_id, name, date, time } = entry;
  const why = entry.kind === "asked" ? t.asked : t.suggested;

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

  const change = () =>
    onChange(
      reminder
        ? {
            id: reminder.id,
            person_id,
            // A repeated one keeps its first day unless that has passed.
            date: reminder.starts < date ? date : reminder.starts,
            time,
            note: reminder.note,
            repeat: reminder.repeat,
          }
        : { ...EMPTY, person_id, date, time },
    );

  return (
    <div className={`${card} flex flex-col gap-1`}>
      <div className="flex items-center gap-3">
        <Avatar id={person_id} name={name} />
        <div className="min-w-0 flex-1">
          <Name id={person_id} name={name} />
          <p className={hint}>{whenText(entry, words) ?? (reminder ? null : why)}</p>
        </div>
        {isToday && <CallLink id={person_id} name={name} />}
      </div>
      {!reminder && time && <p className={hint}>{why}</p>}
      {reminder?.note && <p className="text-xl">{reminder.note}</p>}
      {entry.ask_time && <p className={hint}>{words.family.askTime}</p>}
      {entry.outside_hours && <p className={hint}>{t.outside}</p>}
      {error && (
        <p role="alert" className="text-xl text-danger">
          {words.didntSave}
        </p>
      )}
      <div className="flex flex-wrap items-center justify-between gap-x-5">
        <button type="button" onClick={change} className={quiet}>
          {reminder ? t.change : t.remind}
        </button>
        {isToday && (
          <button
            type="button"
            aria-label={`${name}. ${words.person.talkedToday}`}
            disabled={busy}
            onClick={talked}
            className={`flex min-h-12 items-center gap-2 rounded-full text-lg font-semibold text-accent disabled:opacity-60 ${outline}`}
          >
            <Tick />
            {words.person.talkedToday}
          </button>
        )}
      </div>
    </div>
  );
}

type SuggestedProps = { entries: Entry[]; people: Person[]; onChange: (draft: Draft) => void };

/** Good days to talk that are still to come, to slide through. */
export function Suggested({ entries, people, onChange }: SuggestedProps) {
  const words = useWords();
  return (
    <ul className="-mx-6 flex snap-x scroll-px-6 gap-3 overflow-x-auto px-6 pb-2 [scrollbar-width:none]">
      {entries.map(({ person_id, name, date, time }) => {
        const person = people.find((one) => one.id === person_id);
        return (
          <li
            key={person_id}
            className={`${card} flex w-64 shrink-0 snap-start flex-col justify-between gap-3`}
          >
            <div className="flex items-center gap-3">
              <Avatar id={person_id} name={name} />
              <div className="min-w-0 flex-1">
                <Name id={person_id} name={name} />
                <p className={hint}>{dayHeading(date, words)}</p>
              </div>
            </div>
            {person && <p className="text-lg">{lastTalked(person.days_since, words)}</p>}
            <button
              type="button"
              onClick={() => onChange({ ...EMPTY, person_id, date, time })}
              className={`${quiet} self-start`}
            >
              {words.calendar.remind}
            </button>
          </li>
        );
      })}
    </ul>
  );
}

import type { Words } from "./words";
import { clockText, dateIn, dateText, laterDate, ownZone } from "./times.ts";

export type Repeat = "daily" | "weekly";
/** One thing in the days ahead. The date and time are on the user's own clock. */
export type Entry = {
  person_id: number;
  name: string;
  /** Made by the user, asked for on a call, or worked out by the app. */
  kind: "reminder" | "asked" | "suggested";
  date: string;
  time: string | null;
  outside_hours: boolean;
  /** From a week plan that knew no time that suits. */
  ask_time: boolean;
  reminder: { id: number; starts: string; note: string | null; repeat: Repeat | null } | null;
};

/** A day on which they talked. */
export type Talked = { person_id: number; name: string; date: string };
/** A call that someone else makes, from a week plan. We don't know if it takes place. */
export type Planned = {
  circle_id: number;
  person_id: number;
  name: string;
  caller_name: string;
  /** Which question from the fixed list. */
  ask: string;
  date: string;
  time: string | null;
  time_there: string | null;
  /** The day where the person lives. */
  their_day: string;
};
export type Calendar = { ahead: Entry[]; talked: Talked[]; planned: Planned[] };

/** Without "a good day to talk" on a day when someone else has the turn to call them. */
export function toShow({ ahead, planned }: Calendar): Entry[] {
  return ahead.filter(
    ({ kind, person_id, date }) =>
      kind !== "suggested" ||
      !planned.some((call) => call.person_id === person_id && call.date === date),
  );
}

export const MONTHS_BACK = 1; // talks are shown for a month
export const MONTHS_AHEAD = 12; // a reminder can be a year away
export const WEEKS_BACK = 9; // enough for the same months, counting weeks from today
export const WEEKS_AHEAD = 56;
const DAY_MS = 86_400_000;

/** "2026-12" and 1 give "2027-01". */
export function laterMonth(month: string, by: number) {
  const [year, number] = month.split("-").map(Number);
  return new Date(Date.UTC(year, number - 1 + by, 1)).toISOString().slice(0, 7);
}

/** Its dates, after a blank for each day of the first week that is in the month before. */
export function daysOf(month: string): (string | null)[] {
  const first = new Date(`${month}-01`);
  const count = (Date.parse(`${laterMonth(month, 1)}-01`) - first.getTime()) / DAY_MS;
  return [
    ...Array<null>(first.getUTCDay()).fill(null), // Sunday is 0
    ...Array.from({ length: count }, (_, n) => laterDate(`${month}-01`, n)),
  ];
}

/** How many weeks on from the one that begins today. */
export function weekOf(date: string, today: string) {
  return Math.floor((Date.parse(date) - Date.parse(today)) / DAY_MS / 7);
}

export function weekFrom(today: string, week: number) {
  return Array.from({ length: 7 }, (_, n) => laterDate(today, week * 7 + n));
}

/** Whether it shows on that day. The API gives the next one, and a repeated one goes on from it. */
export function isOn({ date, reminder }: Entry, day: string) {
  if (day === date) return true;
  if (!reminder?.repeat || day < date) return false;
  return reminder.repeat === "daily" || (Date.parse(day) - Date.parse(date)) % (7 * DAY_MS) === 0;
}

/** What the form holds. `id` is there when a saved one is being changed. */
export type Draft = {
  id?: number;
  person_id: number | null;
  date: string | null;
  time: string | null;
  note: string | null;
  repeat: Repeat | null;
  /** What was heard, when it was filled in by voice. */
  said?: string;
};

export const EMPTY: Draft = { person_id: null, date: null, time: null, note: null, repeat: null };

/** "Today", "Tomorrow" or "Sunday, 27 December", as a heading. */
export function dayHeading(date: string, t: Words) {
  const today = dateIn(ownZone());
  const name =
    date === today
      ? t.times.today
      : date === laterDate(today, 1)
        ? t.times.tomorrow
        : dateText(date, t);
  return name.charAt(0).toUpperCase() + name.slice(1);
}

/** "6 PM, every week", or null when there is nothing to say. */
export function whenText({ time, reminder }: Entry, t: Words) {
  const repeat = reminder?.repeat;
  const often = repeat && (repeat === "daily" ? t.times.everyDay : t.calendar.weekly);
  return [time && clockText(time, t), often].filter(Boolean).join(" · ") || null;
}

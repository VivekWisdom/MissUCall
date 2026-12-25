import type { Words } from "./words";
import { clockText, dateIn, dateText, laterDate, ownZone } from "./times";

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
  reminder: { id: number; starts: string; note: string | null; repeat: Repeat | null } | null;
};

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

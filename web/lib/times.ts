import { WORDS, type Words } from "./words";

/** The person's own clock and calendar: "HH:MM" and "YYYY-MM-DD" where they live. */
export type Times = {
  usual: { days: number[]; from: string; to: string }[]; // Monday is 0
  once: { date: string; from: string; to: string }[];
  away: { from: string; to: string }[];
};
/** Two moments, as the API sends them. */
export type Slot = { start: string; end: string };

export const NO_TIMES: Times = { usual: [], once: [], away: [] };
export const OPENS = "09:00";
export const CLOSES = "20:00";
export const INDIA = "Asia/Kolkata";
const DAY_MS = 86_400_000;
// For screens that don't pass their words yet. Delete it once they all do.
const ENGLISH = WORDS.en;

/** "Mon" to "Sun". 1 January 2024 was a Monday. */
export function dayNames(t: Words) {
  const day = new Intl.DateTimeFormat(t.locale, { weekday: "short", timeZone: "UTC" });
  return [1, 2, 3, 4, 5, 6, 7].map((date) => day.format(Date.UTC(2024, 0, date)));
}

/** Browsers still use an old name for India's zone, which would show up as a second one. */
export function zoneName(zone: string) {
  return zone === "Asia/Calcutta" ? INDIA : zone;
}

export function ownZone() {
  return zoneName(Intl.DateTimeFormat().resolvedOptions().timeZone);
}

export function dateIn(zone: string, moment = new Date()) {
  return new Intl.DateTimeFormat("en-CA", {
    timeZone: zone,
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
  }).format(moment);
}

export function laterDate(date: string, days: number) {
  return new Date(Date.parse(date) + days * DAY_MS).toISOString().slice(0, 10);
}

/** How far ahead of UTC a zone is at that moment, in milliseconds. */
function ahead(zone: string, moment: Date) {
  const parts = new Intl.DateTimeFormat("en-US", {
    timeZone: zone,
    hourCycle: "h23",
    year: "numeric",
    month: "numeric",
    day: "numeric",
    hour: "numeric",
    minute: "numeric",
  }).formatToParts(moment);
  const get = (type: string) => Number(parts.find((part) => part.type === type)?.value);
  const there = Date.UTC(get("year"), get("month") - 1, get("day"), get("hour"), get("minute"));
  return there - Math.floor(moment.getTime() / 60_000) * 60_000;
}

/** The moment when their clock shows this. Asked twice, in case their clocks change that day. */
function momentOf(date: string, clock: string, zone: string) {
  const wall = Date.parse(`${date}T${clock}:00Z`);
  const near = new Date(wall - ahead(zone, new Date(wall)));
  return new Date(wall - ahead(zone, near));
}

export function sameClock(zone: string, moment = new Date()) {
  return ahead(zone, moment) === ahead(ownZone(), moment);
}

/** "6 PM" or "6:30 PM", and "সন্ধ্যা ৬টা" or "সন্ধ্যা ৬:৩০" in Bengali. */
export function clockIn(zone: string, moment = new Date(), t = ENGLISH) {
  const time = { timeZone: zone, hour: "numeric", minute: "2-digit" } as const;
  if (t.language === "en") {
    return new Intl.DateTimeFormat("en-US", time).format(moment).replace(":00", "");
  }
  const parts = new Intl.DateTimeFormat(t.locale, { ...time, hour12: true, dayPeriod: "short" })
    .formatToParts(moment);
  const get = (type: string) => parts.find((part) => part.type === type)?.value ?? "";
  // Intl puts the part of the day last, and has a bookish word for night.
  const day = get("dayPeriod").replace("রাত্রি", "রাত");
  return `${day} ${get("hour")}${get("minute") === "০০" ? "টা" : `:${get("minute")}`}`;
}

function clockText(clock: string, t: Words) {
  return clockIn("UTC", new Date(`2000-01-01T${clock}:00Z`), t);
}

export function fromTo({ from, to }: { from: string; to: string }, t: Words) {
  return t.times.fromTo(clockText(from, t), clockText(to, t));
}

export function slotIn(zone: string, { start, end }: Slot, t = ENGLISH) {
  return t.times.fromTo(clockIn(zone, new Date(start), t), clockIn(zone, new Date(end), t));
}

/** "today", "tomorrow" or "on Sunday, 27 December", by the calendar in that zone. */
export function dayIn(zone: string, moment: Date, t = ENGLISH) {
  const date = dateIn(zone, moment);
  const today = dateIn(zone);
  if (date === today) return t.times.today;
  return date === laterDate(today, 1) ? t.times.tomorrow : t.times.onDate(dateText(date, t));
}

export function dateText(date: string, t: Words) {
  return new Date(date).toLocaleDateString(t.locale, {
    timeZone: "UTC",
    weekday: "long",
    day: "numeric",
    month: "long",
  });
}

export function daysText(days: number[], t: Words) {
  const chosen = [...days].sort((a, b) => a - b);
  if (chosen.length === 7) return t.times.everyDay;
  if (chosen.join() === "0,1,2,3,4") return t.times.weekdays;
  if (chosen.join() === "5,6") return t.times.weekends;
  const names = dayNames(t);
  return chosen.map((day) => names[day]).join(", ");
}

/** The user's own time for one of theirs, or null when both clocks show the same. */
export function forYou(
  date: string,
  { from, to }: { from: string; to: string },
  zone: string,
  t: Words,
) {
  if (!date || !from || !to) return null; // still being filled in
  const start = momentOf(date, from, zone);
  const end = momentOf(date, to, zone);
  if (sameClock(zone, start)) return null;
  const mine = ownZone();
  const day = dateIn(mine, start);
  const shift = day === date ? 0 : day < date ? -1 : 1;
  return t.times.forYou(clockIn(mine, start, t), clockIn(mine, end, t), shift);
}

/** The next date there that falls on one of these days. Clocks can change, so it matters which. */
export function nextDate(days: number[], zone: string) {
  const today = dateIn(zone);
  const weekday = (new Date(today).getUTCDay() + 6) % 7;
  const wait = Math.min(...days.map((day) => (day - weekday + 7) % 7));
  return laterDate(today, days.length ? wait : 0);
}

/** What to put right before saving, or null. The API checks again. */
export function problemWith({ usual, once, away }: Times, { times: t } = ENGLISH) {
  if (usual.some(({ days }) => !days.length)) return t.noDays;
  for (const { from, to } of [...usual, ...once]) {
    if (!from || !to) return t.noClock;
    if (from < OPENS || to > CLOSES) return t.outsideHours;
    if (to <= from) return t.wrongOrder;
  }
  if (once.some(({ date }) => !date)) return t.noDate;
  if (away.some(({ from, to }) => !from || !to)) return t.noDates;
  if (away.some(({ from, to }) => to < from)) return t.wrongDates;
  return null;
}

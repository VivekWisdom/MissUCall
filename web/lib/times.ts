/** The person's own clock and calendar: "HH:MM" and "YYYY-MM-DD" where they live. */
export type Times = {
  usual: { days: number[]; from: string; to: string }[]; // Monday is 0
  once: { date: string; from: string; to: string }[];
  away: { from: string; to: string }[];
};
/** Two moments, as the API sends them. */
export type Slot = { start: string; end: string };

export const NO_TIMES: Times = { usual: [], once: [], away: [] };
export const DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];
export const OPENS = "09:00";
export const CLOSES = "20:00";
export const INDIA = "Asia/Kolkata";
const DAY_MS = 86_400_000;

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

/** "6 PM" or "6:30 PM". */
export function clockIn(zone: string, moment = new Date()) {
  return new Intl.DateTimeFormat("en-US", {
    timeZone: zone,
    hour: "numeric",
    minute: "2-digit",
  })
    .format(moment)
    .replace(":00", "");
}

function clockText(clock: string) {
  return clockIn("UTC", new Date(`2000-01-01T${clock}:00Z`));
}

export function fromTo({ from, to }: { from: string; to: string }) {
  return `${clockText(from)} to ${clockText(to)}`;
}

export function slotIn(zone: string, { start, end }: Slot) {
  return `${clockIn(zone, new Date(start))} to ${clockIn(zone, new Date(end))}`;
}

/** "today", "tomorrow" or "on Sunday, 27 December", by the calendar in that zone. */
export function dayIn(zone: string, moment: Date) {
  const date = dateIn(zone, moment);
  const today = dateIn(zone);
  if (date === today) return "today";
  return date === laterDate(today, 1) ? "tomorrow" : `on ${dateText(date)}`;
}

export function dateText(date: string) {
  return new Date(date).toLocaleDateString("en-IN", {
    timeZone: "UTC",
    weekday: "long",
    day: "numeric",
    month: "long",
  });
}

export function daysText(days: number[]) {
  const chosen = [...days].sort((a, b) => a - b);
  if (chosen.length === 7) return "Every day";
  if (chosen.join() === "0,1,2,3,4") return "Monday to Friday";
  if (chosen.join() === "5,6") return "Weekends";
  return chosen.map((day) => DAYS[day]).join(", ");
}

/** The user's own time for one of theirs, or null when both clocks show the same. */
export function forYou(date: string, { from, to }: { from: string; to: string }, zone: string) {
  if (!date || !from || !to) return null; // still being filled in
  const start = momentOf(date, from, zone);
  const end = momentOf(date, to, zone);
  if (sameClock(zone, start)) return null;
  const mine = ownZone();
  const day = dateIn(mine, start);
  const shift = day === date ? "" : day < date ? ", the day before" : ", the day after";
  return `For you: ${clockIn(mine, start)} to ${clockIn(mine, end)}${shift}`;
}

/** The next date there that falls on one of these days. Clocks can change, so it matters which. */
export function nextDate(days: number[], zone: string) {
  const today = dateIn(zone);
  const weekday = (new Date(today).getUTCDay() + 6) % 7;
  const wait = Math.min(...days.map((day) => (day - weekday + 7) % 7));
  return laterDate(today, days.length ? wait : 0);
}

/** What to put right before saving, or null. The API checks again. */
export function problemWith({ usual, once, away }: Times) {
  if (usual.some(({ days }) => !days.length)) return "Choose at least one day for each usual time.";
  for (const { from, to } of [...usual, ...once]) {
    if (!from || !to) return "Fill in both times, or remove that one.";
    if (from < OPENS || to > CLOSES) return "Calls are only between 9 AM and 8 PM where they live.";
    if (to <= from) return "Each time has to end after it starts.";
  }
  if (once.some(({ date }) => !date)) return "Choose a date, or remove that one.";
  if (away.some(({ from, to }) => !from || !to)) return "Fill in both dates, or remove them.";
  if (away.some(({ from, to }) => to < from)) return "The last date has to come after the first.";
  return null;
}

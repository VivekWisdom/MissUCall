import type { Usual } from "./times.ts";
import { clockText, dateText } from "./times.ts";
import type { Words } from "./words";

export type Caller = { key?: string; name: string; timezone: string; free: Usual };
export type Kind = "family" | "friends";
export type Circle = {
  id: number;
  kind: Kind;
  name: string;
  /** The user's own free times. */
  free: Usual;
  callers: Caller[];
  /** Only for friends. For a family it is everyone. */
  people: number[];
};
export type Part = "morning" | "afternoon" | "evening";
/** No time, on these days or until one. Or a person would like a part of the day, or a caller
 * hands calls `to` another one. "you" is the user. As in core/week.py. */
export type Change = {
  until?: string | null;
  days?: string[];
  person_id?: number | null;
  caller?: string | null;
  part?: Part | null;
  to?: string | null;
};
export type Line = {
  person_id: number;
  name: string;
  caller: string;
  caller_name: string;
  /** Which question from the fixed list. */
  ask: string;
  date: string;
  time: string | null;
  time_there: string | null;
};
export type Plan = {
  id: string;
  starts: string;
  ends: string;
  changes: Change[];
  /** Which of the changes couldn't be followed for every call. */
  not_everywhere: number[];
  lines: Line[];
  left_out: string[];
};
/** What came of a change in the user's own words: a draft, or a question to put to them. */
export type Answered = {
  outcome: "plan" | "who" | "day" | "cannot" | "missed";
  word: string | null;
  could_be: string[];
};
/** What the calendar holds once a plan is used. `day` is the first one with a call. */
export type Used = { day: string | null; yours: number; others: number };
export const YOU = "you";
/** As in core/week.py. */
export const MOST_CALLERS = 5;
export const MOST_FRIENDS = 8;

/** Every question of the fixed list, by its name. No name is in both lists: a test checks it. */
export function questions({ question: t }: Words): Record<string, string> {
  return { ...t.family, ...t.friends };
}

/** Whom a change is about, in a list with both callers and people. */
export function keyOf({ caller, person_id }: Change) {
  return caller ?? `p${person_id}`;
}

/** What was understood, in one line. */
export function changeText(change: Change, name: (key: string) => string, plan: Plan, words: Words) {
  const t = words.family;
  const { until, part, to } = change;
  const who = name(keyOf(change));
  const days = change.days?.length ? change.days.map((day) => dateText(day, words)).join("; ") : null;
  if (!part && !to) {
    return days ? t.noTimeOn(who, days) : t.awayUntil(who, dateText(until ?? plan.ends, words));
  }
  const wishes = { morning: t.wishMorning, afternoon: t.wishAfternoon, evening: t.wishEvening };
  const what = part
    ? wishes[part](who)
    : change.caller === YOU
      ? t.youHandOver(name(to ?? ""))
      : to === YOU
        ? t.handsToYou(who)
        : t.handsOver(who, name(to ?? ""));
  const whole = !until || until >= plan.ends;
  return `${what} (${days ?? (whole ? t.thisWeek : t.until(dateText(until, words)))})`;
}

/** "Monday, 28 December, 6 PM (4:30 PM where Mammi is)", or only the day. */
export function whenOf(
  { date, time, time_there, name }: Pick<Line, "date" | "time" | "time_there" | "name">,
  words: Words,
) {
  const day = dateText(date, words);
  if (!time) return day;
  const there = time_there && ` (${words.family.there(clockText(time_there, words), name)})`;
  return `${day}, ${clockText(time, words)}${there || ""}`;
}

/** The plan as the user sends it. Nobody in it is "you" there, so the user's name is used. */
export function planText(plan: Plan, words: Words) {
  const t = words.family;
  const asks = questions(words);
  const calls = plan.lines.map((line) =>
    [
      whenOf(line, words),
      t.theyCall(line.caller_name, line.name),
      !line.time && t.askTime,
      asks[line.ask] && t.ask(asks[line.ask]),
    ]
      .filter(Boolean)
      .join("\n"),
  );
  return [t.weekTitle, ...calls].join("\n\n");
}

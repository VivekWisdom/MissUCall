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
/** Someone is away or busy until that day. "you" is the user. */
export type Change = { until: string; person_id?: number | null; caller?: string | null };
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
  lines: Line[];
  left_out: string[];
};
export const YOU = "you";
/** As in core/week.py. */
export const MOST_CALLERS = 5;
export const MOST_FRIENDS = 8;

/** Every question of the fixed list, by its name. No name is in both lists: a test checks it. */
export function questions({ question: t }: Words): Record<string, string> {
  return { ...t.family, ...t.friends };
}

/** "Monday, 28 December, 6 PM (4:30 PM where Mammi is)", or only the day. */
export function whenOf({ date, time, time_there, name }: Line, words: Words) {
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

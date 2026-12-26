import type { Person } from "./people";
import type { Words } from "./words";

/** For someone under 18: nothing that looks back on being a child. */
const YOUNG = ["stuck", "eaten", "again", "quote", "tomorrow"] as const;

type Asked = Pick<Person, "id" | "relation" | "is_adult">;

/**
 * One light question from a fixed list. No model writes or picks it. It changes each day, and
 * `step` gives the next one. `day` is a date such as 2026-12-27.
 */
export function questionFor(person: Asked, day: string, step: number, words: Words): string {
  const { family, friends } = words.question;
  const list = !person.is_adult
    ? YOUNG.map((key) => friends[key])
    : Object.values(person.relation === "friend" ? friends : family);
  const days = Math.floor(Date.parse(day) / 86_400_000);
  return list[(days + person.id + step) % list.length];
}

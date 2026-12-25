import type { Language } from "../languages.ts";
import type { Words } from "./index.ts";
import { en } from "./en.ts";

/**
 * A language as one list of texts, by path: { "today.call": "{0} को कॉल करें" }. {0} and {1} are
 * what the English function is given. Where the English depends on a number, there is a text for
 * each case, such as "today.since" and "today.since#one".
 */
export type Flat = Record<string, string>;

const one = (days: unknown) => (days === 1 ? "#one" : "");

/** Which of its texts a sentence uses. `cases` has every ending that must exist. */
export const CASES: Record<string, { cases: string[]; pick: (...given: never[]) => string }> = {
  "today.since": { cases: ["", "#one"], pick: one },
  "today.nextUp": { cases: ["", "#one"], pick: (_name: string, days: number) => one(days) },
  "people.talked": { cases: ["", "#one"], pick: one },
  "personForm.every": {
    cases: ["", "#1", "#3", "#7", "#14", "#30"],
    pick: (days: number) => ([1, 3, 7, 14, 30].includes(days) ? `#${days}` : ""),
  },
  "times.forYou": {
    cases: ["", "#before", "#after"],
    pick: (_from: string, _to: string, shift: number) =>
      shift < 0 ? "#before" : shift > 0 ? "#after" : "",
  },
  clock: {
    cases: ["#morning", "#afternoon", "#evening", "#night"],
    pick: (hour: number) =>
      hour >= 4 && hour < 12
        ? "#morning"
        : hour >= 12 && hour < 16
          ? "#afternoon"
          : hour >= 16 && hour < 20
            ? "#evening"
            : "#night",
  },
};

// Letters after which a name takes the second ending: Malayalam vowels, and the Latin ones.
const VOWEL_LAST = /[അ-ഹാ-ൌaeiouy]$/i;

/** `{0:നെ|യെ}` adds an ending that depends on how the name ends, as Malayalam needs. */
export function fill(text: string, given: unknown[]) {
  return text.replace(/\{(\d)(?::([^|}]*)\|([^}]*))?\}/g, (_, at, first = "", second = "") => {
    const value = String(given[Number(at)]);
    return value + (VOWEL_LAST.test(value) ? second : first);
  });
}

/** Every text that a flat file must have. */
export function flatKeys(words: object = en, path = ""): string[] {
  return Object.entries(words).flatMap(([key, value]) => {
    const here = path + key;
    if (here === "language" || here === "locale") return [];
    if (value !== null && typeof value === "object") return flatKeys(value, `${here}.`);
    return CASES[here] ? CASES[here].cases.map((ending) => here + ending) : [here];
  });
}

/** The same shape as the English, with the sentences of a flat file. */
export function fromFlat(flat: Flat, language: Language, locale: string): Words {
  function build(words: object, path: string): object {
    return Object.fromEntries(
      Object.entries(words).map(([key, value]) => {
        const here = path + key;
        if (value !== null && typeof value === "object") return [key, build(value, `${here}.`)];
        if (typeof value !== "function") return [key, flat[here]];
        const pick = CASES[here]?.pick as ((...given: unknown[]) => string) | undefined;
        return [key, (...given: unknown[]) => fill(flat[here + (pick?.(...given) ?? "")], given)];
      }),
    );
  }
  return { ...(build(en, "") as Words), language, locale };
}

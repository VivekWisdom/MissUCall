import { type CallLanguage, yourNameIn } from "./call-languages";
import type { Slot, Times } from "./times";

export type Style = "warm" | "neutral" | "happy" | "expressive" | "sad";
export type Refusal = "stopped" | "language_off" | "no_consent" | "outside_hours";

export type Person = {
  id: number;
  name: string;
  relation: string;
  timezone: string;
  /** Of their calls. The user's screens have their own. */
  language: CallLanguage;
  is_adult: boolean;
  is_practice: boolean;
  every_days: number;
  availability: Times;
  /** null when the user hasn't said, or for the practice person. */
  suits_now: boolean | null;
  good_today: Slot[] | null;
  next_good: Slot | null;
  opening_style: Style;
  mood_enabled: boolean;
  mood_refused: boolean;
  consent_at: string | null;
  stopped: boolean;
  days_since: number | null;
  cannot_ring: Refusal | null;
};

export const STEPS = [
  "how",
  "kept",
  "name",
  "sound",
  "voice",
  "people",
  "practice",
  "ready",
] as const;
export type Step = (typeof STEPS)[number];

export type Me = {
  setup_step: Step | "done";
  is_visitor: boolean;
  name: string;
  consented: boolean;
  styles: Opening[];
  /** Of the screens. */
  language: "en" | "bn";
  /** The ones a person can be called in. */
  call_languages: CallLanguage[];
};

type Opening = {
  style: Style;
  recorded: boolean;
  /** In Hindi. */
  says: string;
  says_in: Partial<Record<CallLanguage, string>>;
};

/** The words this person hears first in a cloned voice, and the language they are in. */
export function openingFor({ says, says_in }: Opening, me: Me, person?: Person) {
  const lang = person && says_in[person.language] ? person.language : "hi";
  const text = (says_in[lang] ?? says)
    .replaceAll("{person}", person?.name ?? "…")
    .replaceAll("{user}", yourNameIn(lang, me.name));
  return { lang, text };
}

/** Stored in lower case, because sentences use them: "your aunt". */
export const RELATIONS = [
  "wife",
  "husband",
  "partner",
  "daughter",
  "son",
  "mother",
  "father",
  "sister",
  "brother",
  "grandmother",
  "grandfather",
  "granddaughter",
  "grandson",
  "aunt",
  "uncle",
  "niece",
  "nephew",
  "cousin",
  "mother-in-law",
  "father-in-law",
  "sister-in-law",
  "brother-in-law",
  "friend",
];

export function capitalise(text: string) {
  return text.charAt(0).toUpperCase() + text.slice(1);
}

export const STYLE: Record<Style, string> = {
  warm: "Warm",
  neutral: "Neutral",
  happy: "Happy",
  expressive: "Expressive",
  sad: "Sad",
};

export const WHY_NOT: Record<Refusal, string> = {
  stopped: "They asked for no more calls from this app, so you can’t call them here.",
  language_off:
    "Calls in their language are switched off for now. You can choose another one in their details.",
  no_consent: "You can call them from here once they’ve said yes to it.",
  outside_hours: "Calls from here are only between 9 AM and 8 PM where they live.",
};

export function lastTalked(days: number | null) {
  if (days === null) return "No last talk noted";
  if (days === 0) return "Talked today";
  return days === 1 ? "Talked yesterday" : `Talked ${days} days ago`;
}

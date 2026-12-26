import { type CallLanguage, yourNameIn } from "./call-languages";
import type { Language } from "./languages";
import type { Slot, Times } from "./times";
import type { Words } from "./words";

export type Style = "warm" | "neutral" | "happy" | "expressive" | "sad";
export type Refusal = "stopped" | "may_have_stopped" | "language_off" | "no_consent" | "outside_hours";

/** The same as in core/age.py. A test compares the two. */
export const AGE_GROUPS = ["under_13", "13_17", "18_39", "40_59", "60_74", "75_plus"] as const;
export type AgeGroup = (typeof AGE_GROUPS)[number];
/** The AI never chats with them, and their mood is never noted. */
export const MINORS: AgeGroup[] = ["under_13", "13_17"];
/** Speaking slower and waiting longer start switched on for them. */
export const STARTS_SLOW: AgeGroup[] = ["75_plus"];

export type Person = {
  id: number;
  name: string;
  relation: string;
  timezone: string;
  /** Of their calls. The user's screens have their own. */
  language: CallLanguage;
  is_adult: boolean;
  /** null for someone added before there were groups. */
  age_group: AgeGroup | null;
  speak_slower: boolean;
  wait_longer: boolean;
  is_practice: boolean;
  every_days: number;
  availability: Times;
  /** null when the user hasn't said, or for the practice person. */
  suits_now: boolean | null;
  good_today: Slot[] | null;
  next_good: Slot | null;
  opening_style: Style;
  mood_enabled: boolean;
  /** Whether the AI stays on their calls to translate, when the two use different languages. */
  translate_calls: boolean;
  /** The last four digits of the number they ring from, if the user saved it. */
  phone_ending: string | null;
  mood_refused: boolean;
  consent_at: string | null;
  stopped: boolean;
  /** Whether they have an account and are connected with the user. Never who ended it. */
  connection: "none" | "on" | "ended";
  /** Heard after a phone call. Our calls are paused until the user has asked them. */
  may_have_stopped: boolean;
  days_since: number | null;
  cannot_ring: Refusal | null;
};

export const STEPS = [
  "how",
  "kept",
  "name",
  "sound",
  "hours",
  "voice",
  "people",
  "practice",
  "ready",
] as const;
export type Step = (typeof STEPS)[number];

export type Me = {
  setup_step: Step | "done";
  /** Their space ends by itself, unless they sign in. */
  is_visitor: boolean;
  signed_in: boolean;
  name: string;
  /** They still have the name we gave them, so it isn't theirs. */
  name_is_made_up: boolean;
  consented: boolean;
  styles: Opening[];
  /** Of the screens. */
  language: Language;
  /** The ones a person can be called in. */
  call_languages: CallLanguage[];
  can_translate: boolean;
  /** People can ring them on a number that the AI answers. */
  has_line: boolean;
  /** Whether the phone app is ready, so that people can be invited to it. */
  can_ring_phones: boolean;
  /** Only the owner: how calls ended, and what went wrong. */
  sees_numbers: boolean;
  /** Messages in the user's own voice are switched on. */
  can_send_messages: boolean;
  /** For this browser's notifications. Null: there are none. */
  notify_key: string | null;
};

type Opening = {
  style: Style;
  recorded: boolean;
  /** In Hindi. */
  says: string;
  says_in: Partial<Record<CallLanguage, string>>;
};

/** What a new person's calls start in. Most families talk in the language someone reads in. */
export function likelyCallLanguage(me?: Me): CallLanguage {
  const reads = me?.language ?? "en";
  return reads !== "en" && me?.call_languages.includes(reads) ? reads : "hi";
}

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

function capitalise(text: string) {
  return text.charAt(0).toUpperCase() + text.slice(1);
}

/** "Aunt", or what the user typed themselves. */
export function relationName(relation: string, t: Words) {
  const known: Record<string, string> = t.relations;
  return known[relation] ?? capitalise(relation);
}

/** The same inside a sentence: "your aunt". */
export function relationInside(relation: string, t: Words) {
  return RELATIONS.includes(relation) ? relationName(relation, t).toLowerCase() : relation;
}

export function lastTalked(days: number | null, { people: t }: Words) {
  if (days === null) return t.talkedUnknown;
  return days === 0 ? t.talkedToday : t.talked(days);
}

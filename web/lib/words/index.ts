import { bn } from "./bn";
import { en } from "./en";

/** Of the user's screens. The language of a call is a separate setting, on each person. */
export type Language = "en" | "bn";
export type Words = typeof en;

export const WORDS: Record<Language, Words> = { en, bn };

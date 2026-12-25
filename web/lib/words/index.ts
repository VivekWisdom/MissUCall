import { htmlLang, type Language } from "../languages.ts";
import { en } from "./en.ts";
import { type Flat, fromFlat } from "./flat.ts";

export type { Language };
export type Words = typeof en;

const loaded: Partial<Record<Language, Words>> = { en };

/** A flat file for each language but English and Bengali. Fetched only when someone chooses it. */
const FILES: Record<Exclude<Language, "en" | "bn">, () => Promise<{ default: Flat }>> = {
  hi: () => import("./more/hi.json"),
  ta: () => import("./more/ta.json"),
  te: () => import("./more/te.json"),
  kn: () => import("./more/kn.json"),
  ml: () => import("./more/ml.json"),
  mr: () => import("./more/mr.json"),
  gu: () => import("./more/gu.json"),
  pa: () => import("./more/pa.json"),
  od: () => import("./more/od.json"),
};

/** The words for a language, or nothing while they are still to be fetched. */
export function wordsIn(language: Language): Words | undefined {
  return loaded[language];
}

export async function loadWords(language: Language) {
  if (loaded[language] || language === "en") return;
  if (language === "bn") loaded.bn = (await import("./bn.ts")).bn;
  // Latin digits, which people are used to on a phone, even where the browser would use others.
  else loaded[language] = fromFlat((await FILES[language]()).default, language, localeOf(language));
}

export function localeOf(language: Language) {
  return `${htmlLang(language)}-IN-u-nu-latn`;
}

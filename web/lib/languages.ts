/**
 * The languages the app works in, for calls and for the user's screens, in the order they are
 * offered. The two are chosen apart. `core/language.py` has the same ones.
 */
export const LANGUAGES = {
  en: { own: "English" },
  hi: { own: "हिन्दी" },
  bn: { own: "বাংলা" },
  ta: { own: "தமிழ்" },
  te: { own: "తెలుగు" },
  kn: { own: "ಕನ್ನಡ" },
  ml: { own: "മലയാളം" },
  mr: { own: "मराठी" },
  gu: { own: "ગુજરાતી" },
  pa: { own: "ਪੰਜਾਬੀ" },
  od: { own: "ଓଡ଼ିଆ" },
} as const;

export type Language = keyof typeof LANGUAGES;
export const ALL_LANGUAGES = Object.keys(LANGUAGES) as Language[];

export function isLanguage(value: unknown): value is Language {
  return typeof value === "string" && Object.hasOwn(LANGUAGES, value);
}

/** For text from a call: a line that couldn't be translated is still in English. */
export function langOf(text: string) {
  return /[\u0900-\u0d7f]/.test(text) ? undefined : "en";
}

/** What browsers call it. Sarvam's code for Odia is its own. */
export function htmlLang(language: Language) {
  return language === "od" ? "or" : language;
}

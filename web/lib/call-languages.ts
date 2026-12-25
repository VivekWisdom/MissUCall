import { isLanguage, type Language } from "./languages.ts";

export type CallLanguage = Language;

type About = {
  /** No fluent speaker has checked it yet, and the app says so. */
  isNew?: boolean;
  /** The made-up names, as core/language.py writes them. A test compares the two. */
  you: string;
  them: string;
  /** What to answer when a practice call asks if they're free. */
  yes: string;
};

/** The languages a call can be in, named in `lib/words`. The API says which are switched on. */
export const CALL_LANGUAGE: Record<CallLanguage, About> = {
  hi: { you: "रोहन", them: "मम्मी", yes: "हाँ, बोलो" },
  en: { you: "Rohan", them: "Mammi", yes: "Yes, go ahead" },
  bn: { isNew: true, you: "রোহন", them: "মাম্মি", yes: "হ্যাঁ, বলো" },
  ta: { isNew: true, you: "ரோஹன்", them: "மம்மி", yes: "ஆமா, சொல்லுங்க" },
  te: { isNew: true, you: "రోహన్", them: "మమ్మీ", yes: "అవును, చెప్పండి" },
  kn: { isNew: true, you: "ರೋಹನ್", them: "ಮಮ್ಮಿ", yes: "ಹೌದು, ಹೇಳಿ" },
  ml: { isNew: true, you: "രോഹൻ", them: "മമ്മി", yes: "അതെ, പറയൂ" },
  mr: { isNew: true, you: "रोहन", them: "मम्मी", yes: "हो, बोला" },
  gu: { isNew: true, you: "રોહન", them: "મમ્મી", yes: "હા, બોલો" },
  pa: { isNew: true, you: "ਰੋਹਨ", them: "ਮੰਮੀ", yes: "ਹਾਂ, ਦੱਸੋ" },
  od: { isNew: true, you: "ରୋହନ", them: "ମମ୍ମୀ", yes: "ହଁ, କୁହନ୍ତୁ" },
};

/** From a call link. Older links name no language, and those calls were in Hindi. */
export function asCallLanguage(value: unknown): CallLanguage {
  return isLanguage(value) ? value : "hi";
}

/** The user's name as the call says it: only the made-up one changes with the language. */
export function yourNameIn(language: CallLanguage, name: string) {
  const madeUp = Object.values(CALL_LANGUAGE).some(({ you }) => you === name);
  return madeUp ? CALL_LANGUAGE[language].you : name;
}

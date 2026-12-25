export type CallLanguage = "hi" | "en" | "bn";

type About = {
  name: string;
  /** No fluent speaker has checked it yet, and the app says so. */
  isNew?: boolean;
  /** How to type a name, for "…, like मौसी". */
  typing: string;
  /** The made-up names, as core/language.py writes them. A test compares the two. */
  you: string;
  them: string;
  /** What to answer when a practice call asks if they're free. */
  yes: string;
};

/** The languages a call can be in. The API says which of them are switched on. */
export const CALL_LANGUAGE: Record<CallLanguage, About> = {
  hi: {
    name: "Hindi",
    typing: "Hindi script sounds best",
    you: "रोहन",
    them: "मौसी",
    yes: "हाँ, बोलो",
  },
  en: {
    name: "English",
    typing: "English letters sound best",
    you: "Rohan",
    them: "Mausi",
    yes: "Yes, go ahead",
  },
  bn: {
    name: "Bengali",
    isNew: true,
    typing: "Bengali script sounds best",
    you: "রোহন",
    them: "মাসি",
    yes: "হ্যাঁ, বলো",
  },
};

/** "Hindi, English and Bengali", for the landing page. */
export const callLanguages = new Intl.ListFormat("en-GB").format(
  Object.values(CALL_LANGUAGE).map(({ name }) => name),
);

/** From a call link. Older links name no language, and those calls were in Hindi. */
export function asCallLanguage(value: unknown): CallLanguage {
  return value === "en" || value === "bn" ? value : "hi";
}

/** The user's name as the call says it: only the made-up one changes with the language. */
export function yourNameIn(language: CallLanguage, name: string) {
  const madeUp = Object.values(CALL_LANGUAGE).some(({ you }) => you === name);
  return madeUp ? CALL_LANGUAGE[language].you : name;
}

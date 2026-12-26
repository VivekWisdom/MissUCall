"use client";

import {
  createContext,
  useContext,
  useEffect,
  useId,
  useLayoutEffect,
  useRef,
  useState,
  useSyncExternalStore,
} from "react";
import { api } from "@/lib/api";
import { field, hint, label } from "@/lib/ui";
import { ALL_LANGUAGES, htmlLang, isLanguage, type Language, LANGUAGES } from "@/lib/languages";
import type { Me } from "@/lib/people";
import { loadWords, type Words, wordsIn } from "@/lib/words";
import { en } from "@/lib/words/en";
import { SMALL } from "@/lib/words/small";

/** The setting is kept with the user. This copy lets the next visit start in it at once. */
const KEY = "language";
const watching = new Set<() => void>();

/** The language this browser last showed the screens in, even where the page itself is English. */
export function remembered(): Language {
  try {
    const kept = localStorage.getItem(KEY);
    return isLanguage(kept) ? kept : "en";
  } catch {
    return "en";
  }
}

export function remember(language: Language) {
  try {
    if (language === "en") localStorage.removeItem(KEY);
    else localStorage.setItem(KEY, language);
  } catch {
    // The browser keeps nothing for this site, so the screens stay in English.
  }
  tell();
}

function tell() {
  watching.forEach((changed) => changed());
}

/** The same, but English until the words for it are here. */
function shown(): Language {
  const language = remembered();
  return wordsIn(language) ? language : "en";
}

function watch(changed: () => void) {
  watching.add(changed);
  window.addEventListener("storage", changed); // changed in another tab
  return () => {
    watching.delete(changed);
    window.removeEventListener("storage", changed);
  };
}

// Pages are made beforehand in English. Hides that until React has put the other language in.
const HIDE_ENGLISH = `try{if(localStorage.getItem("${KEY}"))document.currentScript.parentElement.style.visibility="hidden"}catch{}`;

// So that an answer from before a choice was saved can't undo that choice.
let saving = 0;
let saves = 0;

async function save(language: Language) {
  saving += 1;
  try {
    await api("/api/me", { method: "PATCH", json: { language } });
  } finally {
    saving -= 1;
    saves += 1;
  }
}

/** Whether we are inside `Screens`, and whether this browser has a space to save a choice in. */
const Inside = createContext<{ screens: boolean; me: Me | null }>({ screens: false, me: null });

/** Whose space it is. Null until we know, and without a space. */
export function useMe() {
  return useContext(Inside).me;
}

/** Reads the browser itself, so that parts of a page React wakes later still start in English. */
function useLanguage(which: () => Language) {
  return useSyncExternalStore<Language>(watch, which, () => "en");
}

/** The language chosen in this browser, also outside `Screens`. */
export function useChosenLanguage() {
  return useLanguage(remembered);
}

/** The words for the user's language. Always English outside `Screens`, as on the landing page. */
export function useWords(): Words {
  const language = useLanguage(shown);
  return (useContext(Inside).screens && wordsIn(language)) || en;
}

/**
 * A word in every language at once, with CSS showing the one that `Screens` is in. For the few
 * behind their own Suspense, such as the tabs, which would otherwise show in English for a moment.
 */
export function Small({ word }: { word: keyof (typeof SMALL)["en"] }) {
  return ALL_LANGUAGES.map((language) => (
    <span key={language} data-only={htmlLang(language)}>
      {SMALL[language][word]}
    </span>
  ));
}

/** Shows everything inside it in the user's language. */
export function Screens({ children }: { children: React.ReactNode }) {
  const language = useLanguage(shown);
  const wanted = useLanguage(remembered);
  const [me, setMe] = useState<Me | null>(null);
  const root = useRef<HTMLDivElement>(null);

  useEffect(() => {
    let active = true;
    const before = saves;
    api<Me>("/api/me").then(
      (found) => {
        if (!active) return;
        if (!saving && saves === before) remember(found.language);
        setMe(found);
      },
      () => {}, // nobody's space yet, or offline: the page itself says so
    );
    return () => {
      active = false;
      setMe(null); // coming back asks again, so an old answer can't undo a new choice
    };
  }, []);

  useEffect(() => {
    // Without them the page stays in English, which is better than nothing.
    loadWords(wanted).then(tell, () => root.current?.style.removeProperty("visibility"));
  }, [wanted]);

  useLayoutEffect(() => {
    if (language === remembered()) root.current?.style.removeProperty("visibility");
  }, [language]);

  return (
    <div ref={root} lang={htmlLang(language)} data-screens={htmlLang(language)} className="contents" suppressHydrationWarning>
      <script
        type={typeof window === "undefined" ? "text/javascript" : "text/plain"}
        suppressHydrationWarning
        dangerouslySetInnerHTML={{ __html: HIDE_ENGLISH }}
      />
      <Inside value={{ screens: true, me }}>{children}</Inside>
    </div>
  );
}

/**
 * Changes the language of the screens. Calls have their own, on each person. Without a space the
 * choice stays in this browser, and `TryIt` saves it with the space it opens.
 */
export function LanguageChoice({ withoutSpace = false }: { withoutSpace?: boolean }) {
  const t = useWords();
  const chosen = useLanguage(remembered);
  const hasSpace = useMe() !== null;
  const [busy, setBusy] = useState(false);
  const [failed, setFailed] = useState(false);
  const note = useId();
  if (!hasSpace && !withoutSpace) return null;

  async function choose(language: Language) {
    const before = remembered();
    setFailed(false);
    setBusy(true);
    try {
      await loadWords(language);
      remember(language);
      if (!withoutSpace) await save(language);
    } catch {
      remember(before);
      setFailed(true);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="flex flex-col gap-2">
      <label className="flex flex-col gap-2">
        {/* Someone who can't read the words here can still find the list. */}
        <span className={`${label} flex items-center gap-2`}>
          <Globe />
          {t.choice.label}
        </span>
        <select
          value={chosen}
          disabled={busy}
          aria-describedby={t.choice.isNew ? note : undefined}
          onChange={(event) => void choose(event.target.value as Language)}
          className={field}
        >
          {ALL_LANGUAGES.map((language) => (
            <option key={language} value={language} lang={htmlLang(language)}>
              {LANGUAGES[language].own}
            </option>
          ))}
        </select>
      </label>
      {t.choice.isNew && (
        <p id={note} className={hint}>
          {t.choice.isNew}
        </p>
      )}
      {failed && (
        <p role="alert" className="text-xl text-danger">
          {t.didntSave}
        </p>
      )}
    </div>
  );
}

function Globe() {
  return (
    <svg viewBox="0 0 24 24" aria-hidden className="size-6 fill-none stroke-current stroke-2">
      <circle cx="12" cy="12" r="9" />
      <path d="M3 12h18M12 3c3 3 3.5 6 3.5 9s-.5 6-3.5 9c-3-3-3.5-6-3.5-9S9 6 12 3Z" />
    </svg>
  );
}

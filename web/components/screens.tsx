"use client";

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useLayoutEffect,
  useRef,
  useState,
  useSyncExternalStore,
} from "react";
import { api } from "@/lib/api";
import { hint } from "@/lib/ui";
import { type Language, WORDS, type Words } from "@/lib/words";

/** The setting is kept with the user. This copy lets the next visit start in it at once. */
const KEY = "language";
const watching = new Set<() => void>();

function remembered(): Language {
  try {
    return localStorage.getItem(KEY) === "bn" ? "bn" : "en";
  } catch {
    return "en";
  }
}

function remember(language: Language) {
  try {
    if (language === "en") localStorage.removeItem(KEY);
    else localStorage.setItem(KEY, language);
  } catch {
    // The browser keeps nothing for this site, so the screens stay in English.
  }
  watching.forEach((changed) => changed());
}

function watch(changed: () => void) {
  watching.add(changed);
  window.addEventListener("storage", changed); // changed in another tab
  return () => {
    watching.delete(changed);
    window.removeEventListener("storage", changed);
  };
}

// Pages are made beforehand in English. Hides that until React has put the Bengali in.
const HIDE_ENGLISH = `try{if(localStorage.getItem("${KEY}")==="bn")document.currentScript.parentElement.style.visibility="hidden"}catch{}`;

/** Whether we are inside `Screens`, and whether this browser has a space to save a choice in. */
const Inside = createContext({ screens: false, hasSpace: false, forget: () => {} });

/** Reads the browser itself, so that parts of a page React wakes later still start in English. */
function useLanguage() {
  return useSyncExternalStore<Language>(watch, remembered, () => "en");
}

/** The words for the user's language. Always English outside `Screens`, as on the landing page. */
export function useWords(): Words {
  const language = useLanguage();
  return WORDS[useContext(Inside).screens ? language : "en"];
}

/** For after everything about the user is deleted: this browser forgets the language too. */
export function useForgetLanguage() {
  return useContext(Inside).forget;
}

/**
 * Both languages at once, with CSS showing the one that `Screens` is in. For the few words behind
 * their own Suspense, such as the tabs, which would otherwise show in English for a moment.
 */
export function Both({ text }: { text: (t: Words) => string }) {
  return (
    <>
      <span className="in-[[lang=bn]]:hidden">{text(WORDS.en)}</span>
      <span className="hidden in-[[lang=bn]]:inline">{text(WORDS.bn)}</span>
    </>
  );
}

/** Shows everything inside it in the user's language. */
export function Screens({ children }: { children: React.ReactNode }) {
  const language = useLanguage();
  const [hasSpace, setHasSpace] = useState(false);
  const [turn, setTurn] = useState(0);
  const root = useRef<HTMLDivElement>(null);

  useEffect(() => {
    let active = true;
    api<{ language: Language }>("/api/me").then(
      (me) => {
        if (!active) return;
        remember(me.language);
        setHasSpace(true);
      },
      () => {}, // nobody's space yet, or offline: the page itself says so
    );
    return () => {
      active = false;
      setHasSpace(false); // coming back asks again, so an old answer can't undo a new choice
    };
  }, [turn]);

  const forget = useCallback(() => {
    remember("en");
    setTurn((now) => now + 1); // asks again, because the space may be gone
  }, []);

  useLayoutEffect(() => {
    if (language === remembered()) root.current?.style.removeProperty("visibility");
  }, [language]);

  return (
    <div ref={root} lang={language} className="contents" suppressHydrationWarning>
      <script
        type={typeof window === "undefined" ? "text/javascript" : "text/plain"}
        suppressHydrationWarning
        dangerouslySetInnerHTML={{ __html: HIDE_ENGLISH }}
      />
      <Inside value={{ screens: true, hasSpace, forget }}>{children}</Inside>
    </div>
  );
}

const CHOICES: [Language, string][] = [
  ["en", "English"],
  ["bn", "বাংলা (নতুন)"],
];

/** Changes the language of the screens. Calls have their own, on each person. */
export function LanguageChoice() {
  const t = useWords();
  const { hasSpace } = useContext(Inside);
  const [failed, setFailed] = useState(false);
  if (!hasSpace) return null;

  async function choose(language: Language) {
    setFailed(false);
    remember(language);
    try {
      await api("/api/me", { method: "PATCH", json: { language } });
    } catch {
      remember(t.language);
      setFailed(true);
    }
  }

  return (
    <div className="flex flex-col gap-2">
      <div role="group" aria-label={t.choice.label} className="flex gap-2">
        {CHOICES.map(([language, name]) => (
          <button
            key={language}
            type="button"
            lang={language}
            aria-pressed={language === t.language}
            onClick={() => void choose(language)}
            className="min-h-12 flex-1 rounded-full border-2 border-foreground/20 px-3 text-lg font-semibold focus-visible:outline-4 focus-visible:outline-offset-4 focus-visible:outline-foreground aria-pressed:border-accent aria-pressed:text-accent"
          >
            {name}
          </button>
        ))}
      </div>
      {t.choice.isNew && <p className={hint}>{t.choice.isNew}</p>}
      {failed && (
        <p role="alert" className="text-xl text-danger">
          {t.didntSave}
        </p>
      )}
    </div>
  );
}

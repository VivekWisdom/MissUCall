"use client";

import {
  createContext,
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

/** The language this browser last showed the screens in, even where the page itself is English. */
export function remembered(): Language {
  try {
    return localStorage.getItem(KEY) === "bn" ? "bn" : "en";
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
const Inside = createContext({ screens: false, hasSpace: false });

/** Reads the browser itself, so that parts of a page React wakes later still start in English. */
function useLanguage() {
  return useSyncExternalStore<Language>(watch, remembered, () => "en");
}

/** The words for the user's language. Always English outside `Screens`, as on the landing page. */
export function useWords(): Words {
  const language = useLanguage();
  return WORDS[useContext(Inside).screens ? language : "en"];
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
  const root = useRef<HTMLDivElement>(null);

  useEffect(() => {
    let active = true;
    const before = saves;
    api<{ language: Language }>("/api/me").then(
      (me) => {
        if (!active) return;
        if (!saving && saves === before) remember(me.language);
        setHasSpace(true);
      },
      () => {}, // nobody's space yet, or offline: the page itself says so
    );
    return () => {
      active = false;
      setHasSpace(false); // coming back asks again, so an old answer can't undo a new choice
    };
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
      <Inside value={{ screens: true, hasSpace }}>{children}</Inside>
    </div>
  );
}

const CHOICES: [Language, string][] = [
  ["en", "English"],
  ["bn", "বাংলা (নতুন)"],
];

/**
 * Changes the language of the screens. Calls have their own, on each person. Without a space the
 * choice stays in this browser, and `TryIt` saves it with the space it opens.
 */
export function LanguageChoice({ withoutSpace = false }: { withoutSpace?: boolean }) {
  const t = useWords();
  const { hasSpace } = useContext(Inside);
  const [busy, setBusy] = useState(false);
  const [failed, setFailed] = useState(false);
  if (!hasSpace && !withoutSpace) return null;

  async function choose(language: Language) {
    if (busy) return;
    setFailed(false);
    remember(language);
    if (withoutSpace) return;
    setBusy(true);
    try {
      await save(language);
    } catch {
      remember(t.language);
      setFailed(true);
    } finally {
      setBusy(false);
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
            aria-disabled={busy}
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

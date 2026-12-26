"use client";

import { useState, useSyncExternalStore } from "react";
import { api } from "@/lib/api";
import { forgetGreeting, signingIn } from "@/lib/greeting";
import { stopHere } from "@/lib/notify";
import { inPhoneApp, tellApp } from "@/lib/phone-app";
import type { Me } from "@/lib/people";
import { heading, hint, secondary } from "@/lib/ui";
import { Avatar } from "./avatar";
import { leavePhoneApp } from "./phone-app";
import { remembered, useWords } from "./screens";
import { enter } from "./try-it";

const FAILED = "sign-in=failed"; // the API adds it to the address
const never = () => () => {};

/**
 * Off to Google and back, through our API. A plain link, not Next's: it must never be fetched ahead
 * of a press, and it leaves the app.
 */
export function GoogleSignIn({
  className = secondary,
  to,
}: {
  className?: string;
  /** The page to come back to, by a name the API knows. */
  to?: "connect";
}) {
  const t = useWords().keep;
  const failed = useSyncExternalStore(
    never,
    () => window.location.search.includes(FAILED),
    () => false,
  );
  return (
    <div className="flex flex-col gap-3">
      {failed && (
        <p role="alert" className="text-xl text-danger">
          {t.failed}
        </p>
      )}
      <a
        href="/api/sign-in"
        onClick={(event) => {
          if (inPhoneApp()) {
            event.preventDefault(); // Google refuses to open inside an app
            tellApp({ type: "sign-in", language: remembered() });
          }
          signingIn();
          const back = to ? `&to=${to}` : "";
          event.currentTarget.href = `/api/sign-in?language=${remembered()}${back}`;
        }}
        className={`${className} gap-3`}
      >
        <GoogleMark />
        {t.button}
      </a>
    </div>
  );
}

/** Offers to keep a space that would end by itself, or says that it is kept. Nothing for the owner. */
export function KeepSpace({ me }: { me: Me }) {
  const words = useWords();
  const t = words.keep;
  const [busy, setBusy] = useState(false);
  const [failed, setFailed] = useState(false);

  async function signOut() {
    setBusy(true);
    setFailed(false);
    try {
      await stopHere(); // whoever uses this browser next must not see who rang
      await api("/api/sign-out", { method: "POST" });
      leavePhoneApp();
      forgetGreeting();
      enter("/");
    } catch {
      setFailed(true);
      setBusy(false);
    }
  }

  if (me.signed_in) {
    return (
      <section className="flex flex-col gap-3">
        {!me.name_is_made_up && (
          <div className="flex items-center gap-4">
            <Avatar id={me.name.length} name={me.name} />
            <h2 className={`${heading} min-w-0 break-words`}>{t.signedIn(me.name)}</h2>
          </div>
        )}
        <p className="text-xl">{t.kept}</p>
        {failed && (
          <p role="alert" className="text-xl text-danger">
            {words.welcome.failed}
          </p>
        )}
        <button type="button" onClick={signOut} disabled={busy} className={secondary}>
          {t.signOut}
        </button>
      </section>
    );
  }
  if (!me.is_visitor) return null;
  return (
    <section className="flex flex-col gap-3">
      <h2 className={heading}>{t.title}</h2>
      <p className="text-xl">{t.text}</p>
      <GoogleSignIn />
      <p className={hint}>{t.what}</p>
    </section>
  );
}

/** Google's own mark, in the colours their rules ask for. */
function GoogleMark() {
  return (
    <svg viewBox="0 0 48 48" className="size-6 shrink-0" aria-hidden="true">
      <path fill="#EA4335" d="M24 9.5c3.54 0 6.71 1.22 9.21 3.6l6.85-6.85C35.9 2.38 30.47 0 24 0 14.62 0 6.51 5.38 2.56 13.22l7.98 6.19C12.43 13.72 17.74 9.5 24 9.5z" />
      <path fill="#4285F4" d="M46.98 24.55c0-1.57-.15-3.09-.38-4.55H24v9.02h12.94c-.58 2.96-2.26 5.48-4.78 7.18l7.73 6c4.51-4.18 7.09-10.36 7.09-17.65z" />
      <path fill="#FBBC05" d="M10.53 28.59c-.48-1.45-.76-2.99-.76-4.59s.27-3.14.76-4.59l-7.98-6.19C.92 16.46 0 20.12 0 24c0 3.88.92 7.54 2.56 10.78l7.97-6.19z" />
      <path fill="#34A853" d="M24 48c6.48 0 11.93-2.13 15.89-5.81l-7.73-6c-2.15 1.45-4.92 2.3-8.16 2.3-6.26 0-11.57-4.22-13.47-9.91l-7.98 6.19C6.51 42.62 14.62 48 24 48z" />
    </svg>
  );
}

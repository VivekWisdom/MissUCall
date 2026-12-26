"use client";

import { useEffect, useState } from "react";
import { useLoad } from "@/lib/api";
import { type Notifying, notifying, startHere, stopHere, testHere } from "@/lib/notify";
import type { Me } from "@/lib/people";
import { card, heading, hint, quiet, secondary } from "@/lib/ui";
import { useWords } from "./screens";

/** What this browser does now, and a way to change it. Null until it is known. */
function useNotifying() {
  const [state, setState] = useState<Notifying | null>(null);
  const [busy, setBusy] = useState(false);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    let active = true;
    // People come back here from their browser's settings.
    const look = () =>
      notifying().then(
        (found) => active && setState(found),
        () => {}, // the rest of the page already says that nothing answers
      );
    look();
    window.addEventListener("focus", look);
    return () => {
      active = false;
      window.removeEventListener("focus", look);
    };
  }, []);

  async function change(action: () => Promise<Notifying | void>) {
    setBusy(true);
    setFailed(false);
    try {
      const now = await action();
      if (now) setState(now);
      return true;
    } catch {
      setFailed(true);
      return false;
    } finally {
      setBusy(false);
    }
  }

  return { state, busy, failed, change };
}

function Failed() {
  return (
    <p role="alert" className="text-xl text-danger">
      {useWords().welcome.failed}
    </p>
  );
}

export function NotificationSettings({ publicKey }: { publicKey: string }) {
  const words = useWords();
  const t = words.notify;
  const { state, busy, failed, change } = useNotifying();
  const [sent, setSent] = useState(false);

  return (
    <section className="flex flex-col gap-3">
      <h2 className={heading}>{t.title}</h2>
      <p className={hint}>{t.about}</p>
      <p className={hint}>{words.help.limits}</p>
      <div className="flex flex-col gap-3" aria-live="polite">
        {state === "on" && <p className="text-xl">{sent ? t.sent : t.on}</p>}
        {(state === "blocked" || state === "iphone" || state === "cant") && (
          <p className="text-xl">{t[state]}</p>
        )}
        {state === "off" && busy && <p className={hint}>{t.turning}</p>}
        {failed && <Failed />}
      </div>
      {state === "off" && (
        <button
          type="button"
          disabled={busy}
          onClick={() => change(() => startHere(publicKey))}
          className={secondary}
        >
          {t.turnOn}
        </button>
      )}
      {state === "on" && (
        <>
          <button
            type="button"
            disabled={busy}
            onClick={async () => setSent(await change(testHere))}
            className={secondary}
          >
            {t.test}
          </button>
          <button
            type="button"
            disabled={busy}
            onClick={() => {
              setSent(false);
              change(async () => {
                await stopHere();
                return "off";
              });
            }}
            className={quiet}
          >
            {t.turnOff}
          </button>
        </>
      )}
    </section>
  );
}

const LATER = "notify-later"; // they said "Not now", so Today never asks again

function saidLater() {
  try {
    return localStorage.getItem(LATER) !== null;
  } catch {
    return true; // it couldn't be kept, and asking on every visit is worse than never
  }
}

/** Offers it once on Today, where a call would show up. Settings always has it. */
export function NotificationOffer() {
  const { data: me } = useLoad<Me>("/api/me");
  return me?.notify_key ? <Offer publicKey={me.notify_key} /> : null;
}

function Offer({ publicKey }: { publicKey: string }) {
  const words = useWords();
  const t = words.notify;
  const { state, busy, failed, change } = useNotifying();
  const [closed, setClosed] = useState(false);

  if (state !== "off" || closed || saidLater()) return null;
  return (
    <section className={`${card} flex flex-col gap-3`}>
      <p className="text-xl">{t.about}</p>
      <p className={hint}>{words.help.limits}</p>
      {busy && (
        <p role="status" className={hint}>
          {t.turning}
        </p>
      )}
      {failed && <Failed />}
      <button
        type="button"
        disabled={busy}
        onClick={() => change(() => startHere(publicKey))}
        className={secondary}
      >
        {t.turnOn}
      </button>
      <button
        type="button"
        onClick={() => {
          try {
            localStorage.setItem(LATER, "1");
          } catch {}
          setClosed(true);
        }}
        className={quiet}
      >
        {t.later}
      </button>
    </section>
  );
}

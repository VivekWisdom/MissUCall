"use client";

import type { Room } from "livekit-client";
import Link from "next/link";
import { useEffect, useRef, useState, useSyncExternalStore } from "react";
import { Loading } from "@/components/loading";
import { useWords } from "@/components/screens";
import { ApiError, api } from "@/lib/api";
import { type Access, isMicrophoneDenied, joinCall } from "@/lib/call";
import { danger, quiet, secondary } from "@/lib/ui";

type Help = {
  /** phone: they rang from an ordinary phone, so there is nothing to join. */
  state: "phone" | "telling" | "open" | "together" | "gone";
  name: string | null;
  phone_ending: string;
};

const POLL_MS = 2000;

const watchHash = (changed: () => void) => {
  window.addEventListener("hashchange", changed);
  return () => window.removeEventListener("hashchange", changed);
};

/** What the notification of an emergency opens. The call's ID sits after the #, as in call links. */
export function HelpScreen() {
  const id = useSyncExternalStore(watchHash, () => window.location.hash.slice(1), () => null);
  if (id === null) return <Page />;
  return <Alert key={id} id={id} />;
}

function Page({ children = <Loading /> }: { children?: React.ReactNode }) {
  return (
    <main className="mx-auto flex w-full max-w-md flex-1 flex-col justify-between gap-6 px-6 py-8">
      {children}
    </main>
  );
}

function Alert({ id }: { id: string }) {
  const words = useWords();
  const t = words.help;
  const [help, setHelp] = useState<Help | null>(null);
  const [missing, setMissing] = useState(false);
  const [talking, setTalking] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const roomRef = useRef<Room | null>(null);
  const path = `/api/help/${encodeURIComponent(id)}`;
  // A phone call can't be joined, and someone who has gone can only be rung.
  const settled = help?.state === "phone" || help?.state === "gone" || missing;

  useEffect(() => () => void roomRef.current?.disconnect(), []);

  useEffect(() => {
    if (talking || settled) return;
    let active = true;
    const look = () =>
      api<Help>(path).then(
        (found) => active && setHelp(found),
        // Only a clear no ends it. A missed look is tried again.
        (reason) => {
          const no = reason instanceof ApiError && reason.status < 500;
          if (active && no) setMissing(true);
        },
      );
    void look();
    const timer = setInterval(look, POLL_MS);
    return () => {
      active = false;
      clearInterval(timer);
    };
  }, [path, talking, settled]);

  async function join() {
    setBusy(true);
    setError(null);
    try {
      const access = await api<Access>(`${path}/join`, { method: "POST" });
      roomRef.current = await joinCall(access, {
        onEnd: () => {
          roomRef.current = null;
          setTalking(false); // and look again whether they are still there
        },
      });
      setTalking(true);
    } catch (reason) {
      const gone = reason instanceof ApiError && reason.status === 409;
      if (gone) setHelp((now) => now && { ...now, state: "gone" });
      else setError(isMicrophoneDenied(reason) ? words.ring.allowMicrophone : words.ring.couldntJoin);
    } finally {
      setBusy(false);
    }
  }

  if (!help && !missing) return <Page />;

  const state = talking ? "together" : help?.state;
  const ringThem = state === "gone" || state === "phone";
  const known = Boolean(help?.name);
  const what =
    state === "together"
      ? words.ring.emergencyTogether
      : state === "phone"
        ? known
          ? t.phone
          : help?.phone_ending
            ? t.stranger
            : t.hidden
        : state
          ? t[state]
          : t.expired;

  return (
    <Page>
      <div className="flex flex-1 flex-col justify-center gap-4" aria-live="polite">
        <h1 className="text-3xl leading-tight font-semibold text-balance text-danger">
          {help?.name ? words.ring.emergency(help.name) : words.line.urgent}
        </h1>
        <p className={ringThem ? "text-xl" : "text-2xl"}>{what}</p>
        {state === "phone" && help?.phone_ending && (
          <p className="text-lg">{t.ending(help.phone_ending)}</p>
        )}
        {ringThem && <p className="text-lg">{t.busy}</p>}
        {(ringThem || missing) && <p className="text-lg">{t.noAnswer}</p>}
        {error && (
          <p role="alert" className="text-xl text-danger">
            {error}
          </p>
        )}
      </div>
      <div className="flex flex-col gap-3">
        {state === "open" && (
          <button type="button" onClick={join} disabled={busy} className={danger}>
            {t.join}
          </button>
        )}
        {(ringThem || missing) && (
          <a href="tel:112" className={secondary}>
            {t.call112}
          </a>
        )}
        {talking ? (
          <button
            type="button"
            onClick={() => void roomRef.current?.disconnect()}
            className={secondary}
          >
            {words.ring.leave}
          </button>
        ) : (
          <Link href="/" className={`${quiet} flex items-center justify-center`}>
            {words.ring.backToToday}
          </Link>
        )}
      </div>
    </Page>
  );
}

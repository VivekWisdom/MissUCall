"use client";

import Link from "next/link";
import { useCallback, useEffect, useRef, useState } from "react";
import { LoadFailed } from "@/components/load-failed";
import { Loading } from "@/components/loading";
import { OurTime } from "@/components/our-time";
import { useWords } from "@/components/screens";
import { ApiError, api, limitReached, useLoad } from "@/lib/api";
import { isMicrophoneDenied } from "@/lib/call";
import { goIn, leave, stateOf, WATCH_MS } from "@/lib/direct";
import type { Person } from "@/lib/people";
import { CALL_PAGE } from "@/lib/to-them";
import { danger, primary, quiet, secondary } from "@/lib/ui";
import { Now, useLine } from "./line";

type Phase =
  | "ready"
  | "unusual" // outside the times the user noted for them
  | "ringing"
  | "talking"
  | "talked"
  | "unanswered"
  | "silent"
  | "jumbo"
  | "told";

/** Ringing someone who has an account too. No AI is in it, until they don't answer. */
export function TalkScreen({ personId }: { personId: string }) {
  const path = `/api/people/${encodeURIComponent(personId)}`;
  const { data: person, failed, reload } = useLoad<Person>(path);
  const words = useWords();
  if (!person) return failed ? <LoadFailed error={failed} onRetry={reload} /> : <Loading />;
  if (person.connection !== "on") {
    return (
      <>
        <Now what={words.ring.cannotCall(person.name)} />
        <Link href={`/people/${person.id}`} className={secondary}>
          {words.setupReady.see(person.name)}
        </Link>
      </>
    );
  }
  return <Ring person={person} />;
}

function Ring({ person }: { person: Person }) {
  const words = useWords();
  const { ring, account: t } = words;
  const { name } = person;
  const [phase, setPhase] = useState<Phase>("ready");
  const [call, setCall] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const ringing = useRef<string | null>(null); // to stop their phone if the user leaves

  const over = useCallback(() => {
    if (call) void leave(call, "end").catch(() => null);
    setPhase((now) => (now === "jumbo" ? "told" : now === "talking" ? "talked" : now));
  }, [call]);
  const { enter, hangUp, status } = useLine(over);

  useEffect(
    () => () => {
      if (ringing.current) void leave(ringing.current, "end").catch(() => null);
    },
    [],
  );

  useEffect(() => {
    if (phase !== "ringing" || !call) return;
    let active = true;
    const timer = setInterval(async () => {
      const state = await stateOf(call).catch(() => null); // a missed one is harmless
      if (!active || !state || state === "ringing") return;
      active = false;
      clearInterval(timer);
      ringing.current = null;
      if (state === "ended") return setPhase("unanswered");
      try {
        await enter(await goIn(call, "join"));
        setPhase("talking");
      } catch {
        void leave(call, "end").catch(() => null);
        setError(ring.couldntJoin);
        setPhase("ready");
      }
    }, WATCH_MS);
    return () => {
      active = false;
      clearInterval(timer);
    };
  }, [phase, call, enter, ring]);

  async function start(confirmed: boolean) {
    setBusy(true);
    setError(null);
    try {
      // Asked for before their phone rings, so nobody answers into silence.
      const microphone = await navigator.mediaDevices.getUserMedia({ audio: true });
      microphone.getTracks().forEach((track) => track.stop());
      const made = await api<{ id: string; silent: boolean }>("/api/direct", {
        method: "POST",
        json: { person_id: person.id, confirmed },
      });
      setCall(made.id);
      ringing.current = made.silent ? null : made.id;
      setPhase(made.silent ? "silent" : "ringing");
    } catch (reason) {
      if (reason instanceof ApiError && reason.detail === "outside_their_times") {
        return setPhase("unusual");
      }
      const blocked = isMicrophoneDenied(reason) && ring.allowMicrophone;
      setError(blocked || limitReached(reason, words) || ring.didntStart);
    } finally {
      setBusy(false);
    }
  }

  async function toJumbo() {
    if (!call) return;
    setBusy(true);
    setError(null);
    try {
      await enter(await goIn(call, "jumbo"));
      setPhase("jumbo");
    } catch (reason) {
      const blocked = isMicrophoneDenied(reason) && ring.allowMicrophone;
      setError(blocked || limitReached(reason, words) || ring.didntStart);
    } finally {
      setBusy(false);
    }
  }

  function giveUp() {
    ringing.current = null;
    if (call) void leave(call, "end").catch(() => null);
    setPhase("unanswered");
  }

  const problem = error && (
    <p role="alert" className="text-xl text-danger">
      {error}
    </p>
  );
  const back = (
    <Link href="/" className={`${quiet} flex items-center justify-center`}>
      {ring.backToToday}
    </Link>
  );

  // The AI heard an emergency in what the user themselves said.
  if (status?.outcome === "emergency") {
    const { callNow112, call112 } = CALL_PAGE[words.language];
    return (
      <>
        <Now what={callNow112} />
        <a href="tel:112" className={danger}>
          {call112}
        </a>
        {phase === "told" && back}
      </>
    );
  }

  switch (phase) {
    case "ready":
    case "unusual":
      return (
        <>
          <Now
            logo="together"
            what={phase === "ready" ? ring.call(name) : ring.callAnyway(name)}
            more={t.noAi}
          />
          <div className="flex flex-col gap-4">
            {problem}
            <button
              type="button"
              disabled={busy}
              className={primary}
              onClick={() => start(phase === "unusual")}
            >
              {busy ? words.oneMoment : ring.callNow}
            </button>
            <Link href={`/ring?person=${person.id}&link=1`} className={secondary}>
              {t.linkInstead}
            </Link>
            {back}
          </div>
        </>
      );
    case "ringing":
      return (
        <>
          <Now logo="together" what={t.calling(name)} more={t.noAi} />
          <button type="button" className={danger} onClick={giveUp}>
            {ring.leave}
          </button>
        </>
      );
    case "talking":
    case "jumbo": {
      const jumbo = phase === "jumbo";
      const logo = !jumbo ? "together" : !status || status.state === "opening" ? "hello" : "company";
      return (
        <>
          <Now
            logo={logo}
            what={jumbo ? t.jumboHere : ring.talking(name)}
            more={jumbo ? undefined : t.noAi}
          />
          <button type="button" className={danger} onClick={hangUp}>
            {ring.leave}
          </button>
        </>
      );
    }
    case "unanswered":
    case "silent":
      return (
        <>
          <Now
            logo="calm"
            what={phase === "silent" ? t.silent(name) : t.noAnswer(name)}
            more={t.offer}
          />
          <div className="flex flex-col gap-4">
            {problem}
            <button type="button" disabled={busy} className={primary} onClick={toJumbo}>
              {busy ? words.oneMoment : t.toJumbo}
            </button>
            {phase === "unanswered" && (
              <button
                type="button"
                disabled={busy}
                className={secondary}
                onClick={() => start(true)}
              >
                {ring.ringAgain}
              </button>
            )}
            <Link href={`/ring?person=${person.id}&link=1`} className={secondary}>
              {t.linkInstead}
            </Link>
            {back}
          </div>
        </>
      );
    case "told":
      return (
        <>
          <Now
            logo={status?.outcome === "companion" ? "goodbye" : "calm"}
            what={status?.outcome === "stopped" ? t.apart(name) : ring.ended}
            more={status?.outcome === "companion" ? t.jumboTells(name) : undefined}
          />
          {back}
        </>
      );
    case "talked":
      return (
        <>
          <Now logo="together" what={ring.youTalked(name)} />
          <div className="text-left">
            <OurTime person={person} />
          </div>
          {back}
        </>
      );
  }
}

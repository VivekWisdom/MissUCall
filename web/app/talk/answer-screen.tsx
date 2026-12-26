"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { Loading } from "@/components/loading";
import { OurTime } from "@/components/our-time";
import { useWords } from "@/components/screens";
import { isMicrophoneDenied } from "@/lib/call";
import { goIn, leave, type Rings, stateOf, WATCH_MS, whoRings } from "@/lib/direct";
import { danger, primary, quiet, secondary } from "@/lib/ui";
import { Now, useLine } from "./line";

type Phase = "looking" | "ringing" | "talking" | "talked" | "missed" | "over";

/** Someone rings the user. Opened by a notification, or by the bar on an open page. */
export function AnswerScreen() {
  const words = useWords();
  const { ring, account: t } = words;
  const [call, setCall] = useState<Rings | null>(null);
  const [phase, setPhase] = useState<Phase>("looking");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const { enter, hangUp } = useLine(() => {
    if (call) void leave(call.id, "end").catch(() => null);
    setPhase("talked");
  });

  useEffect(() => {
    let active = true;
    const id = window.location.hash.slice(1);
    whoRings().then(
      ({ call: found }) => {
        if (!active) return;
        const rings = found?.id === id ? found : null;
        setCall(rings);
        setPhase(rings ? "ringing" : "over");
      },
      () => active && setPhase("over"),
    );
    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    if (phase !== "ringing" || !call || busy) return;
    let active = true;
    const timer = setInterval(async () => {
      const state = await stateOf(call.id).catch(() => null);
      if (!active || !state || state === "ringing") return;
      setPhase(state === "ended" ? "missed" : "over"); // or another of their phones answered
    }, WATCH_MS);
    return () => {
      active = false;
      clearInterval(timer);
    };
  }, [phase, call, busy]);

  async function answer(id: string) {
    setBusy(true);
    setError(null);
    try {
      // First, so that the caller never waits in a call with nobody in it.
      const microphone = await navigator.mediaDevices.getUserMedia({ audio: true });
      microphone.getTracks().forEach((track) => track.stop());
      await enter(await goIn(id, "answer"));
      setPhase("talking");
    } catch (reason) {
      setError(isMicrophoneDenied(reason) ? ring.allowMicrophone : ring.couldntJoin);
    } finally {
      setBusy(false);
    }
  }

  function decline(id: string) {
    void leave(id, "decline").catch(() => null);
    setPhase("over");
  }

  if (phase === "looking") return <Loading />;
  const back = (
    <Link href="/" className={`${quiet} flex items-center justify-center`}>
      {ring.backToToday}
    </Link>
  );
  if (!call || phase === "over") {
    return (
      <>
        <Now logo="calm" what={ring.ended} />
        {back}
      </>
    );
  }
  if (phase === "ringing") {
    return (
      <>
        <Now logo="calm" what={t.rings(call.name)} more={t.noAi} />
        <div className="flex flex-col gap-4">
          {error && (
            <p role="alert" className="text-xl text-danger">
              {error}
            </p>
          )}
          <button
            type="button"
            disabled={busy}
            className={primary}
            onClick={() => void answer(call.id)}
          >
            {busy ? words.oneMoment : t.answer}
          </button>
          <button
            type="button"
            disabled={busy}
            className={secondary}
            onClick={() => decline(call.id)}
          >
            {ring.notNowButton}
          </button>
        </div>
      </>
    );
  }
  if (phase === "talking") {
    return (
      <>
        <Now logo="together" what={ring.talking(call.name)} more={t.noAi} />
        <button type="button" className={danger} onClick={hangUp}>
          {ring.leave}
        </button>
      </>
    );
  }
  return (
    <>
      <Now
        logo={phase === "talked" ? "goodbye" : "calm"}
        what={phase === "talked" ? ring.youTalked(call.name) : t.missed(call.name)}
      />
      {phase === "talked" ? (
        <div className="text-left">
          <OurTime person={{ id: call.person_id }} />
        </div>
      ) : (
        <Link href={`/talk?person=${call.person_id}`} className={primary}>
          {t.callBack}
        </Link>
      )}
      {back}
    </>
  );
}

"use client";

import type { Room } from "livekit-client";
import { useEffect, useRef, useState } from "react";
import { LogoMark } from "@/components/logo/logo-mark";
import { type CallStatus, isMicrophoneDenied, joinCall, talkWithoutAi } from "@/lib/call";
import type { CallLanguage } from "@/lib/call-languages";
import { htmlLang } from "@/lib/languages";
import type { LogoState } from "@/lib/logo-motion";
import { CALL_PAGE } from "@/lib/to-them";
import { secondary } from "@/lib/ui";

type Phase =
  | "ready"
  | "connecting"
  | "live"
  | "ended"
  | "blocked"
  | "failed"
  | "stopped"
  | "busy"
  | "usedUp";

/** The elephant is the AI, so it leaves the logo only once the AI has left the call. */
function logoFor(phase: Phase, status: CallStatus | null, aiHere: boolean): LogoState {
  if (phase === "ready") return "ringing";
  if (phase === "live") {
    if (status?.state === "connected" && !aiHere) return "together";
    return !status || status.state === "opening" ? "hello" : "company";
  }
  const talked = status?.outcome === "connected" || status?.outcome === "companion";
  return phase === "ended" && talked ? "goodbye" : "calm";
}

/** The page has no data about the person, so the link says which language to use. */
export function CallScreen({ language }: { language: CallLanguage }) {
  const words = CALL_PAGE[language];
  const [phase, setPhase] = useState<Phase>("ready");
  const [status, setStatus] = useState<CallStatus | null>(null);
  const [aiHere, setAiHere] = useState(true);
  const [otherHere, setOtherHere] = useState(false);
  const [caption, setCaption] = useState<string | null>(null);
  const roomRef = useRef<Room | null>(null);

  useEffect(() => () => void roomRef.current?.disconnect(), []);

  async function answer() {
    setPhase("connecting");
    setStatus(null);
    setCaption(null);
    try {
      // The call ID sits after the # so that it never reaches a server log.
      const id = window.location.hash.slice(1);
      const response = await fetch(`/api/calls/${encodeURIComponent(id)}/answer`, {
        method: "POST",
      });
      if (response.status === 409) return setPhase("stopped");
      if (response.status === 429) {
        // Only a full line is worth trying again soon. The others are limits for the day.
        const { detail } = await response.json().catch(() => ({}));
        return setPhase(detail === "busy" ? "busy" : "usedUp");
      }
      if (!response.ok) throw new Error("the call could not be answered");
      roomRef.current = await joinCall(await response.json(), {
        onAudio: () => setPhase("live"),
        onStatus: setStatus,
        onAi: setAiHere,
        onOther: setOtherHere,
        waitsForHelp: true,
        onCaption: setCaption,
        onEnd: () => {
          roomRef.current = null;
          setPhase("ended");
        },
      });
    } catch (error) {
      setPhase(isMicrophoneDenied(error) ? "blocked" : "failed");
    }
  }

  const inCall = phase === "connecting" || phase === "live";
  const emergency = status?.outcome === "emergency";
  const translating = phase === "live" && status?.state === "translating";
  const connected = translating || (phase === "live" && status?.state === "connected");
  const stopped = phase === "stopped" || (phase === "ended" && status?.outcome === "stopped");
  const button =
    "flex min-h-20 w-full items-center justify-center rounded-full px-8 text-3xl font-semibold text-white focus-visible:outline-4 focus-visible:outline-offset-4 focus-visible:outline-foreground";

  return (
    <main
      lang={htmlLang(language)}
      className="mx-auto flex w-full max-w-md flex-1 flex-col items-center justify-between gap-8 px-6 py-14 text-center"
    >
      <div className="flex flex-1 flex-col justify-center gap-4">
        {!emergency && (
          <LogoMark state={logoFor(phase, status, aiHere)} className="mb-4 size-36 self-center" />
        )}
        <h1 aria-live="polite" className="text-4xl leading-snug font-semibold text-balance">
          {emergency
            ? words.callNow112
            : connected
              ? words.bothOnLine
              : words[phase]}
        </h1>
        {!emergency && (phase === "ready" || inCall) && (
          <p className="text-2xl text-muted">
            {!connected
              ? words.aiWillTalk
              : translating
                ? words.aiIsTranslating
                : aiHere
                ? words.aiIsLeaving
                : words.aiHasLeft}
          </p>
        )}
        {emergency && inCall && !aiHere && (
          <p className="text-2xl">{otherHere ? words.bothOnLine : words.lineStaysOpen}</p>
        )}
        {translating && caption && <p className="text-3xl">{caption}</p>}
      </div>
      {translating && (
        <button
          type="button"
          onClick={() => void talkWithoutAi(window.location.hash.slice(1)).catch(() => null)}
          className={`${secondary} min-h-16 text-2xl`}
        >
          {words.withoutAi}
        </button>
      )}
      {emergency ? (
        <div className="flex w-full flex-col gap-4">
          {/* It leaves the call too, so that nothing here gets in the way of the one to 112. */}
          <a
            href="tel:112"
            onClick={() => void roomRef.current?.disconnect()}
            className={`${button} bg-danger`}
          >
            {words.call112}
          </a>
          {inCall && (
            <button
              type="button"
              onClick={() => void roomRef.current?.disconnect()}
              className={`${secondary} min-h-16 text-2xl`}
            >
              {words.hangUp}
            </button>
          )}
        </div>
      ) : (
        !stopped && phase !== "usedUp" && (
          <button
            type="button"
            onClick={inCall ? () => void roomRef.current?.disconnect() : answer}
            className={`${button} ${inCall ? "bg-danger" : "bg-accent"}`}
          >
            {inCall ? words.hangUp : phase === "ready" ? words.talk : words.talkAgain}
          </button>
        )
      )}
    </main>
  );
}

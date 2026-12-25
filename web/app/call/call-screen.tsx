"use client";

import type { Room } from "livekit-client";
import { useEffect, useRef, useState } from "react";
import { type CallStatus, isMicrophoneDenied, joinCall } from "@/lib/call";

type Phase = "ready" | "connecting" | "live" | "ended" | "blocked" | "failed" | "stopped" | "busy";

const MESSAGE: Record<Phase, string> = {
  ready: "आपके लिए एक कॉल है",
  connecting: "जोड़ रहे हैं…",
  live: "बात कीजिए, हम सुन रहे हैं",
  ended: "कॉल पूरी हुई। धन्यवाद।",
  blocked: "माइक्रोफ़ोन चालू कीजिए, फिर दोबारा दबाइए",
  failed: "कॉल नहीं जुड़ी। दोबारा कोशिश कीजिए।",
  stopped: "अब इस लिंक से कॉल नहीं आएगी।",
  busy: "अभी लाइन व्यस्त है। थोड़ी देर बाद कोशिश कीजिए।",
};

export function CallScreen() {
  const [phase, setPhase] = useState<Phase>("ready");
  const [status, setStatus] = useState<CallStatus | null>(null);
  const [aiHere, setAiHere] = useState(true);
  const roomRef = useRef<Room | null>(null);

  useEffect(() => () => void roomRef.current?.disconnect(), []);

  async function answer() {
    setPhase("connecting");
    setStatus(null);
    try {
      // The call ID sits after the # so that it never reaches a server log.
      const id = window.location.hash.slice(1);
      const response = await fetch(`/api/calls/${encodeURIComponent(id)}/answer`, {
        method: "POST",
      });
      if (response.status === 409) return setPhase("stopped");
      if (response.status === 429) return setPhase("busy");
      if (!response.ok) throw new Error("the call could not be answered");
      roomRef.current = await joinCall(await response.json(), {
        onAudio: () => setPhase("live"),
        onStatus: setStatus,
        onAi: setAiHere,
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
  const connected = phase === "live" && status?.state === "connected";
  const stopped = phase === "stopped" || (phase === "ended" && status?.outcome === "stopped");
  const button =
    "flex min-h-20 w-full items-center justify-center rounded-full px-8 text-3xl font-semibold text-white focus-visible:outline-4 focus-visible:outline-offset-4 focus-visible:outline-foreground";

  return (
    <main className="mx-auto flex w-full max-w-md flex-1 flex-col items-center justify-between gap-8 px-6 py-14 text-center">
      <div className="flex flex-1 flex-col justify-center gap-4">
        <h1 aria-live="polite" className="text-4xl leading-snug font-semibold text-balance">
          {emergency
            ? "अभी 112 पर फ़ोन कीजिए"
            : connected
              ? "आप दोनों अब लाइन पर हैं"
              : MESSAGE[phase]}
        </h1>
        {!emergency && (phase === "ready" || inCall) && (
          <p className="text-2xl text-muted">
            {!connected
              ? "इस कॉल में एक AI आपसे बात करेगा"
              : aiHere
                ? "AI अब जा रहा है"
                : "AI अब इस कॉल में नहीं है"}
          </p>
        )}
      </div>
      {emergency ? (
        <a href="tel:112" className={`${button} bg-danger`}>
          112 पर फ़ोन करें
        </a>
      ) : (
        !stopped && (
          <button
            type="button"
            onClick={inCall ? () => void roomRef.current?.disconnect() : answer}
            className={`${button} ${inCall ? "bg-danger" : "bg-accent"}`}
          >
            {inCall ? "फ़ोन रखें" : phase === "ready" ? "बात करें" : "फिर से बात करें"}
          </button>
        )
      )}
    </main>
  );
}

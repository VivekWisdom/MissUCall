"use client";

import type { Room } from "livekit-client";
import { useEffect, useRef, useState } from "react";
import { type CallStatus, isMicrophoneDenied, joinCall } from "@/lib/call";
import { RecapView } from "./recap";

type Call = { id: string; host_key: string; person: string };

const POLL_MS = 1000;
// Something said during the AI's goodbye can still change the outcome.
const LAST_WORDS_MS = 20_000;
const WAITING: CallStatus = { state: "waiting" };

function describe({ state, outcome, note }: CallStatus, person: string): [string, string?] {
  if (state === "ended") {
    switch (outcome) {
      case "emergency":
        return [
          `${person} may need help now`,
          "The AI told them to call 112 and ended the call. Call them right away.",
        ];
      case "stopped":
        return [`${person} asked us to stop calling`, "The app won't ring them again."];
      case "busy":
        return [`${person} is busy`, note ? `A better time: “${note}”` : undefined];
      case "wrong_person":
        return [`That wasn't ${person}`, "Check who has the link before ringing again."];
      case "no_answer":
        return [`${person} didn't say anything`];
      case "failed":
        return ["The call broke", "The AI apologised and hung up."];
      case "connected":
        return [`You talked to ${person}`];
      case "companion":
        return [`${person} talked to Meera`];
      default:
        return ["The call has ended"];
    }
  }
  const text: Partial<Record<CallStatus["state"], [string, string?]>> = {
    waiting: [`Waiting for ${person} to answer`],
    opening: [`${person} answered`, "The AI is introducing itself in your voice."],
    checking_them: [`${person} answered`, "The AI is asking if they're free."],
    companion: [`Meera is keeping ${person} company`, "You can still join."],
    sharing: [`${person} is saying goodbye`, "Meera is asking what she may tell you."],
    wrap_up: [`${person} is busy`, "The AI is asking for a better time."],
    connected: [`You're talking to ${person}`],
  };
  return text[state] ?? [""];
}

export function RingScreen() {
  const [call, setCall] = useState<Call | null>(null);
  const [status, setStatus] = useState<CallStatus>(WAITING);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);
  const [aiHere, setAiHere] = useState(true);
  const [refused, setRefused] = useState(false);
  const [forgetting, setForgetting] = useState(false);
  const roomRef = useRef<Room | null>(null);
  const [settled, setSettled] = useState(false);
  const ended = status.state === "ended";
  const done = settled || status.state === "connected";

  useEffect(() => () => void roomRef.current?.disconnect(), []);

  useEffect(() => {
    if (!call || done) return;
    let active = true;
    const poll = async () => {
      try {
        const response = await fetch(`/api/calls/${call.id}`, {
          headers: { "X-Host-Key": call.host_key },
        });
        if (!response.ok || !active) return;
        const next: CallStatus = await response.json();
        setStatus((previous) => {
          if (next.state !== "waiting" || previous.state === "waiting") return next;
          // The room is gone, but we had seen the call: it's over.
          return previous.state === "ended" ? previous : { state: "ended" };
        });
      } catch {
        // A missed poll is harmless. The next one catches up.
      }
    };
    const timer = setInterval(poll, POLL_MS);
    return () => {
      active = false;
      clearInterval(timer);
    };
  }, [call, done]);

  useEffect(() => {
    if (!ended) return;
    const timer = setTimeout(() => setSettled(true), LAST_WORDS_MS);
    return () => clearTimeout(timer);
  }, [ended]);

  const asking = status.state === "checking_me";
  useEffect(() => {
    if (!asking || !call) return;
    const title = document.title;
    document.title = `${call.person} is free. Join?`;
    return () => {
      document.title = title;
    };
  }, [asking, call]);

  async function ring() {
    setBusy(true);
    setError(null);
    try {
      // Ask for the microphone now, so the permission prompt doesn't eat the 25 seconds.
      const microphone = await navigator.mediaDevices.getUserMedia({ audio: true });
      microphone.getTracks().forEach((track) => track.stop());
      const response = await fetch("/api/calls", { method: "POST" });
      if (response.status === 409) {
        setRefused(true);
        return;
      }
      if (!response.ok) throw new Error("the call was not created");
      setStatus(WAITING);
      setSettled(false);
      setCopied(false);
      setCall(await response.json());
    } catch (reason) {
      setError(
        isMicrophoneDenied(reason)
          ? "Allow the microphone first, so you can join when they're free."
          : "The call didn't start. Check that the API is running, then try again.",
      );
    } finally {
      setBusy(false);
    }
  }

  async function forget() {
    setBusy(true);
    setError(null);
    try {
      const response = await fetch("/api/practice", { method: "DELETE" });
      if (!response.ok) throw new Error("nothing was deleted");
      setCall(null);
      setStatus(WAITING);
      setRefused(false);
      setForgetting(false);
    } catch {
      setError("That didn't go through. Nothing was deleted.");
    } finally {
      setBusy(false);
    }
  }

  async function respond(join: boolean) {
    if (!call) return;
    setBusy(true);
    setError(null);
    try {
      const response = await fetch(`/api/calls/${call.id}/${join ? "join" : "decline"}`, {
        method: "POST",
        headers: { "X-Host-Key": call.host_key },
      });
      if (!response.ok) throw new Error("the answer was not accepted");
      if (!join) return;
      roomRef.current = await joinCall(await response.json(), {
        onAi: setAiHere,
        onEnd: () => {
          roomRef.current = null;
          setSettled(true);
          setStatus({ state: "ended", outcome: "connected" });
        },
      });
      setStatus({ state: "connected" });
    } catch {
      setError(join ? "Couldn't join. They may have hung up." : "That didn't go through.");
    } finally {
      setBusy(false);
    }
  }

  const primary =
    "min-h-16 w-full rounded-full px-8 text-2xl font-semibold text-white disabled:opacity-60 focus-visible:outline-4 focus-visible:outline-offset-4 focus-visible:outline-foreground";
  const secondary =
    "min-h-14 w-full rounded-full border-2 border-foreground/20 px-8 text-xl font-semibold disabled:opacity-60 focus-visible:outline-4 focus-visible:outline-offset-4 focus-visible:outline-foreground";

  const [title, detail] = !call
    ? refused
      ? ["They asked us to stop calling", "The app won't ring them again."]
      : ["Ring someone you miss", "For now, you play both sides of the call."]
    : asking
      ? [`${call.person} is free now. Join?`]
      : describe(status, call.person);
  const talking = status.state === "connected";
  const note = talking ? (aiHere ? "The AI is leaving." : "The AI has left the call.") : detail;
  const urgent = status.outcome === "emergency";
  const link = call ? `/call#${call.id}` : "";

  return (
    <main className="mx-auto flex w-full max-w-md flex-1 flex-col justify-between gap-8 px-6 py-14">
      <div className="flex flex-1 flex-col justify-center gap-4" aria-live="polite">
        <h1
          className={`text-4xl leading-tight font-semibold text-balance ${urgent ? "text-danger" : ""}`}
        >
          {title}
        </h1>
        {asking && (
          <p className="text-6xl font-semibold text-accent tabular-nums" aria-hidden>
            {Math.ceil(status.seconds_left ?? 0)}
          </p>
        )}
        {note && <p className="text-xl text-muted">{note}</p>}
        {error && <p className="text-xl text-danger">{error}</p>}
      </div>
      {call && ended && status.outcome === "companion" && (
        <RecapView key={call.id} callId={call.id} hostKey={call.host_key} person={call.person} />
      )}

      <div className="flex flex-col gap-3">
        {(!call || ended) && !refused && (
          <button type="button" onClick={ring} disabled={busy} className={`${primary} bg-accent`}>
            {status.outcome === "companion" ? "Call now" : call ? "Ring again" : "Ring them"}
          </button>
        )}
        {call && status.state === "waiting" && (
          <>
            <p className="text-lg text-muted">
              Open their side in another window, or on your phone.
            </p>
            <a
              href={link}
              target="_blank"
              rel="noreferrer"
              className={`${secondary} flex items-center justify-center`}
            >
              Open their side
            </a>
            <button
              type="button"
              className={secondary}
              onClick={async () => {
                await navigator.clipboard.writeText(new URL(link, window.location.href).href);
                setCopied(true);
              }}
            >
              {copied ? "Copied" : "Copy link"}
            </button>
          </>
        )}
        {(asking || status.state === "companion" || status.state === "sharing") && (
          <button
            type="button"
            onClick={() => respond(true)}
            disabled={busy}
            className={`${primary} bg-accent`}
          >
            Join
          </button>
        )}
        {asking && (
          <button
            type="button"
            onClick={() => respond(false)}
            disabled={busy}
            className={secondary}
          >
            Not now
          </button>
        )}
        {talking && (
          <button
            type="button"
            onClick={() => void roomRef.current?.disconnect()}
            className={`${primary} bg-danger`}
          >
            Leave
          </button>
        )}
        {(!call || ended) &&
          (forgetting ? (
            <>
              <p className="text-lg text-muted">
                This deletes every practice call, recap and memory. It can’t be undone.
              </p>
              <button type="button" onClick={forget} disabled={busy} className={secondary}>
                Delete everything
              </button>
              <button type="button" onClick={() => setForgetting(false)} className="min-h-12 text-lg">
                Keep it
              </button>
            </>
          ) : (
            <button
              type="button"
              onClick={() => setForgetting(true)}
              className="min-h-12 text-lg text-muted underline underline-offset-4"
            >
              Start over
            </button>
          ))}
      </div>
    </main>
  );
}

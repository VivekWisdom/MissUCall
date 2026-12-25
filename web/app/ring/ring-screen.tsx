"use client";

import type { Room } from "livekit-client";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useRef, useState } from "react";
import { AnswerHint, PracticeLanguage, usePracticeLanguage } from "@/components/call-language";
import { LoadFailed } from "@/components/load-failed";
import { LogoMark } from "@/components/logo/logo-mark";
import { ApiError, api, limitReached, useLoad } from "@/lib/api";
import { type CallStatus, isMicrophoneDenied, joinCall } from "@/lib/call";
import type { CallLanguage } from "@/lib/call-languages";
import type { LogoState } from "@/lib/logo-motion";
import {
  type Me,
  openingFor,
  type Person,
  type Refusal,
  STYLE,
  type Style,
  WHY_NOT,
} from "@/lib/people";
import { clockIn, dateIn, dayIn, ownZone, sameClock, slotIn } from "@/lib/times";
import { chip, danger, hint, label, primary, quiet, secondary } from "@/lib/ui";
import { RecapView } from "./recap";
import { SendLink } from "./send-link";

type Call = { id: string; host_key: string; person: string; language: CallLanguage };

const POLL_MS = 1000;
// Something said during the AI's goodbye can still change the outcome.
const LAST_WORDS_MS = 20_000;
const WAITING: CallStatus = { state: "waiting" };
const OUTSIDE_THEIR_TIMES = "outside_their_times";

const JOIN_SECONDS = 25;

/** The elephant is the AI, so it leaves the logo only once the AI has left the call. */
function logoFor({ state, outcome }: CallStatus, aiHere: boolean): LogoState {
  switch (state) {
    case "waiting":
      return "ringing";
    case "opening":
      return "hello";
    case "checking_me":
      return "join";
    case "connected":
      return aiHere ? "company" : "together";
    case "ended":
      return outcome === "connected" || outcome === "companion" ? "goodbye" : "calm";
    default:
      return "company";
  }
}

/** `voice` ends a sentence: " in an AI voice". */
function describe(
  { state, outcome, note }: CallStatus,
  person: string,
  voice: string,
): [string, string?] {
  if (state === "ended") {
    switch (outcome) {
      case "emergency":
        return [
          `${person} may need help now`,
          "The AI told them to call 112 and ended the call. Call them right away.",
        ];
      case "stopped":
        return [`${person} asked us to stop calling`, "You can't call them from here again."];
      case "busy":
        return [`${person} is busy`, note ? `A better time: “${note}”` : undefined];
      case "wrong_person":
        return [`That wasn't ${person}`, "Check who has the link before you send another."];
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
    opening: [`${person} answered`, `The AI is introducing itself${voice}.`],
    checking_them: [`${person} answered`, "The AI is asking if they're free."],
    companion: [`Meera is keeping ${person} company`, "You can still join."],
    sharing: [`${person} is saying goodbye`, "Meera is asking what she may tell you."],
    wrap_up: [`${person} is busy`, "The AI is asking for a better time."],
    connected: [`You're talking to ${person}`],
  };
  return text[state] ?? [""];
}

/** Why the app asks before calling outside the times that suit them. */
function notNow({ timezone: zone, availability, next_good }: Person) {
  const today = dateIn(zone);
  const now = availability.away.some(({ from, to }) => from <= today && today <= to)
    ? "You noted today as a date to avoid."
    : `It’s ${clockIn(zone)}${sameClock(zone) ? "" : " where they live"}, which isn’t one of the times that suit them.`;
  if (!next_good) return now;
  const start = new Date(next_good.start);
  const mine = ownZone();
  const [theirs, yours] = [dayIn(zone, start), dayIn(mine, start)];
  const forYou = sameClock(zone, start)
    ? ""
    : ` That’s ${yours === theirs ? "" : `${yours}, `}${slotIn(mine, next_good)} for you.`;
  return `${now} The next good time is ${theirs}, ${slotIn(zone, next_good)}.${forYou}`;
}

/** With nobody named, it calls the practice person. */
export function RingScreen({ personId, inSetup }: { personId: string | null; inSetup: boolean }) {
  const router = useRouter();
  const { data: people, failed, reload } = useLoad<Person[]>("/api/people");
  const { data: me, reload: reloadMe } = useLoad<Me>("/api/me");
  const person = people?.find((one) =>
    personId ? String(one.id) === personId : one.is_practice,
  );
  const [picked, setPicked] = useState<Style | null>(null);
  const reloadAll = useCallback(() => {
    reload();
    reloadMe();
  }, [reload, reloadMe]);
  const [call, setCall] = useState<Call | null>(null);
  const [status, setStatus] = useState<CallStatus>(WAITING);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);
  const [sent, setSent] = useState(false);
  const [aiHere, setAiHere] = useState(true);
  const [refused, setRefused] = useState<Refusal | null>(null);
  const [confirming, setConfirming] = useState(false);
  const practice = usePracticeLanguage(person, () => {
    setRefused(null); // the last one may have been switched off
    reload();
  });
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

  const recorded = me?.styles.filter((one) => one.recorded) ?? [];
  const style =
    recorded.find((one) => one.style === (picked ?? person?.opening_style)) ?? recorded[0];
  const voice = !me ? "" : style ? " in a copy of your voice" : " in an AI voice";

  async function ring(confirmed = false) {
    if (!person) return;
    if (person.suits_now === false && !confirmed) return setConfirming(true);
    setBusy(true);
    setError(null);
    try {
      // Ask for the microphone now, so the permission prompt doesn't eat the 25 seconds.
      const microphone = await navigator.mediaDevices.getUserMedia({ audio: true });
      microphone.getTracks().forEach((track) => track.stop());
      if (picked && picked !== person.opening_style) {
        await api(`/api/people/${person.id}`, {
          method: "PATCH",
          json: { opening_style: picked },
        });
      }
      const made = await api<Omit<Call, "language">>("/api/calls", {
        method: "POST",
        json: { person_id: person.id, confirmed },
      });
      setConfirming(false);
      setStatus(WAITING);
      setSettled(false);
      setCopied(false);
      setSent(false);
      setCall({ ...made, language: practice.language });
    } catch (reason) {
      if (reason instanceof ApiError && reason.status === 409) {
        setCall(null);
        if (reason.detail === OUTSIDE_THEIR_TIMES) {
          reload(); // the page was opened while it still suited them
          return setConfirming(true);
        }
        setRefused(reason.detail as Refusal);
        return;
      }
      setError(
        isMicrophoneDenied(reason)
          ? "Allow the microphone first, so you can join when they're free."
          : (limitReached(reason) ?? "The call didn't start. Try again in a moment."),
      );
    } finally {
      setBusy(false);
    }
  }

  async function backToSetup() {
    // If this doesn't save, setup opens at the practice step again, which is harmless.
    if (call) {
      await api("/api/me/setup", { method: "PUT", json: { step: "ready" } }).catch(() => null);
    }
    router.push("/setup");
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

  const cannot = refused ?? person?.cannot_ring ?? null;
  const [title, detail] = confirming && !cannot && person
    ? [`Call ${person.name} anyway?`, notNow(person)]
    : !call
      ? [
          cannot ? `Can’t call ${person?.name ?? "them"} now` : `Call ${person?.name ?? "someone"}`,
          cannot
            ? WHY_NOT[cannot]
            : person?.is_practice
              ? "This is a practice person. You play both sides of the call."
              : "Their phone won’t ring by itself. You get a link to send them, and they tap it to talk.",
        ]
      : asking
        ? [`${call.person} is free now. Join?`]
        : status.state === "waiting" && !person?.is_practice
          ? [
              sent
                ? `Waiting for ${call.person} to open the link`
                : `Now send ${call.person} the link`,
              `${sent ? "Keep" : "Then come back and keep"} this page open. Once they answer and say they’re free, you get 25 seconds to join.`,
            ]
          : describe(status, call.person, voice);
  const opening = person && me && style && openingFor(style, me, person);
  const talking = status.state === "connected";
  const note = talking ? (aiHere ? "The AI is leaving." : "The AI has left the call.") : detail;
  const urgent = status.outcome === "emergency";
  const link = call ? new URL(`/call?in=${call.language}#${call.id}`, window.location.href).href : "";

  if (!people || !person) {
    return (
      <main className="mx-auto flex w-full max-w-md flex-1 flex-col justify-center gap-4 px-6 py-14">
        {people ? (
          <>
            <p className="text-xl">This person isn’t here any more.</p>
            <Link href="/people" className={secondary}>
              Back to People
            </Link>
          </>
        ) : failed ? (
          <LoadFailed error={failed} onRetry={reloadAll} />
        ) : (
          <p className={hint}>Loading…</p>
        )}
      </main>
    );
  }

  return (
    <main className="mx-auto flex w-full max-w-md flex-1 flex-col justify-between gap-8 px-6 py-14">
      <div className="flex flex-1 flex-col justify-center gap-4" aria-live="polite">
        {call && !confirming && !cannot && !urgent && (
          <LogoMark
            state={logoFor(status, aiHere)}
            left={asking ? (status.seconds_left ?? JOIN_SECONDS) / JOIN_SECONDS : 1}
            className="mb-2 size-28"
          />
        )}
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

      {!call && !cannot && !person.is_practice && person.suits_now === null && (
        <p className="text-xl">
          You haven’t said what times suit them, so the app doesn’t know if now is good.
        </p>
      )}
      {(!call || ended) && person.is_practice && !person.stopped && me && (
        <PracticeLanguage practice={practice} offered={me.call_languages} disabled={busy} />
      )}
      {!call && !cannot && !confirming && me && !style && (
        <p className="text-xl">
          It opens in an AI voice for now.{" "}
          <Link href="/voice" className="font-semibold underline underline-offset-4">
            Record yours
          </Link>{" "}
          to hear it open in your own.
        </p>
      )}
      {!call && !cannot && !confirming && opening && (
        <fieldset className="flex flex-col gap-3">
          <legend className={`${label} mb-3`}>How should it open?</legend>
          <div className="flex flex-wrap gap-2">
            {recorded.map((one) => (
              <label key={one.style} className={chip}>
                <input
                  type="radio"
                  name="style"
                  className="sr-only"
                  checked={one === style}
                  onChange={() => setPicked(one.style)}
                />
                {STYLE[one.style]}
              </label>
            ))}
          </div>
          <p lang={opening.lang} className="text-xl">
            “{opening.text}”
          </p>
        </fieldset>
      )}

      <div className="flex flex-col gap-3">
        {confirming && !cannot && (
          <button type="button" onClick={() => ring(true)} disabled={busy} className={secondary}>
            Yes, make the link
          </button>
        )}
        {(!call || ended) && !cannot && !confirming && (
          <button
            type="button"
            onClick={() => ring()}
            disabled={busy || practice.saving}
            className={primary}
          >
            {!person.is_practice
              ? call
                ? "Make a new call link"
                : "Make a call link"
              : status.outcome === "companion"
                ? "Call now"
                : call
                  ? "Ring again"
                  : "Ring them"}
          </button>
        )}
        {call && status.state === "waiting" && !person.is_practice && (
          <SendLink
            key={call.id}
            person={call.person}
            language={call.language}
            link={link}
            cloned={Boolean(style)}
            onSent={() => setSent(true)}
          />
        )}
        {call && status.state === "waiting" && person.is_practice && (
          <>
            <p className="text-lg text-muted">
              Open their side. <AnswerHint person={call.person} language={call.language} /> Use
              headphones, or open the link on your phone, so the two sides don’t echo.
            </p>
            <a href={link} target="_blank" rel="noreferrer" className={secondary}>
              Open their side
            </a>
            <button
              type="button"
              className={secondary}
              onClick={async () => {
                await navigator.clipboard.writeText(link);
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
            className={primary}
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
            className={danger}
          >
            Leave
          </button>
        )}
        {(!call || ended) &&
          (inSetup ? (
            <button type="button" onClick={backToSetup} className={call ? secondary : quiet}>
              {call ? "Finish setting up" : "Back to setup"}
            </button>
          ) : (
            <Link href="/" className={`${quiet} flex items-center justify-center`}>
              Back to Today
            </Link>
          ))}
      </div>
    </main>
  );
}

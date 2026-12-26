"use client";

import type { Room } from "livekit-client";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useRef, useState } from "react";
import { AnswerHint, PracticeLanguage, usePracticeLanguage } from "@/components/call-language";
import { Fold } from "@/components/fold";
import { LoadFailed } from "@/components/load-failed";
import { Loading } from "@/components/loading";
import { LogoMark } from "@/components/logo/logo-mark";
import { Marked } from "@/components/marked";
import { KeepMoment } from "@/components/keep-moment";
import { AskThem, TheirAnswer } from "@/components/one-question";
import { OurTime } from "@/components/our-time";
import { useWords } from "@/components/screens";
import { ApiError, api, limitReached, useLoad } from "@/lib/api";
import { type CallStatus, isMicrophoneDenied, joinCall, talkWithoutAi } from "@/lib/call";
import type { CallLanguage } from "@/lib/call-languages";
import { htmlLang, langOf } from "@/lib/languages";
import type { LogoState } from "@/lib/logo-motion";
import { type Me, openingFor, type Person, type Refusal, type Style } from "@/lib/people";
import { questionFor } from "@/lib/questions";
import { messageWithLink } from "@/lib/to-them";
import { clockIn, dateIn, dayIn, ownZone, sameClock, slotIn } from "@/lib/times";
import { chip, danger, hint, primary, quiet, secondary } from "@/lib/ui";
import type { Words } from "@/lib/words";
import { RecapView } from "./recap";
import { SendLink } from "./send-link";

type Call = { id: string; host_key: string; person: string; language: CallLanguage; rings: boolean };

const POLL_MS = 1000;
// As long as the phone app rings: RING_LASTS in api/phone.py.
const RING_MS = 60_000;
// Something said during the AI's goodbye can still change the outcome. In an emergency the line opens
// for the user only after the words about 112.
const LAST_WORDS_MS = 40_000;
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

/** `introducing` says which voice the AI opens in. */
function describe(
  { state, outcome, note }: CallStatus,
  person: string,
  introducing: string,
  { ring: t, help: { open: stillThere } }: Words,
): [string, string?] {
  if (state === "help") return [t.emergency(person), stillThere];
  if (state === "connected" && outcome === "emergency") return [t.emergency(person)];
  if (state === "ended") {
    switch (outcome) {
      case "emergency":
        return [t.emergency(person), t.emergencyText];
      case "stopped":
        return [t.stopped(person), t.stoppedText];
      case "busy":
        return [t.busy(person), note ? t.betterTime(note) : undefined];
      case "missed":
        return [t.missed(person), t.missedText(person)];
      case "wrong_person":
        return [t.wrongPerson(person), t.wrongPersonText];
      case "no_answer":
        return [t.saidNothing(person)];
      case "failed":
        return [t.broke, t.brokeText];
      case "connected":
        return [t.youTalked(person)];
      case "companion":
        return [t.talkedToJumbo(person)];
      default:
        return [t.ended];
    }
  }
  const text: Partial<Record<CallStatus["state"], [string, string?]>> = {
    waiting: [t.waiting(person)],
    opening: [t.answered(person), introducing],
    checking_them: [t.answered(person), t.askingIfFree],
    companion: [t.withJumbo(person), t.stillJoin],
    sharing: [t.goodbye(person), t.askingWhatToTell],
    wrap_up: [t.busy(person), t.askingForTime],
    connected: [t.talking(person)],
    translating: [t.talking(person)],
  };
  return text[state] ?? [""];
}

/** Why the app asks before calling outside the times that suit them. */
function notNow({ timezone: zone, availability, next_good }: Person, words: Words) {
  const t = words.ring;
  const today = dateIn(zone);
  const clock = clockIn(zone, undefined, words);
  const now = availability.away.some(({ from, to }) => from <= today && today <= to)
    ? t.awayToday
    : sameClock(zone)
      ? t.notNow(clock)
      : t.notNowThere(clock);
  if (!next_good) return now;
  const start = new Date(next_good.start);
  const mine = ownZone();
  const [theirs, yours] = [dayIn(zone, start, words), dayIn(mine, start, words)];
  const next = t.nextGood(theirs, slotIn(zone, next_good, words));
  if (sameClock(zone, start)) return `${now} ${next}`;
  const times = slotIn(mine, next_good, words);
  return `${now} ${next} ${yours === theirs ? t.nextGoodForYou(times) : t.nextGoodDayForYou(yours, times)}`;
}

/** With nobody named, it calls the practice person. */
export function RingScreen({
  personId,
  inSetup,
  byLink,
}: {
  personId: string | null;
  inSetup: boolean;
  /** They chose the link for someone who has an account too. */
  byLink: boolean;
}) {
  const router = useRouter();
  const words = useWords();
  const t = words.ring;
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
  const [rangOut, setRangOut] = useState(false);
  const [aiHere, setAiHere] = useState(true);
  const [caption, setCaption] = useState<string | null>(null);
  const [refused, setRefused] = useState<Refusal | null>(null);
  const [confirming, setConfirming] = useState(false);
  // The question for this call, or null once it is skipped. In setup there is enough to do.
  const [asked, setAsked] = useState(inSetup ? null : { step: 0, guess: "" });
  const [today] = useState(() => dateIn(ownZone()));
  const practice = usePracticeLanguage(person, () => {
    setRefused(null); // the last one may have been switched off
    reload();
  });
  const roomRef = useRef<Room | null>(null);
  const [settled, setSettled] = useState(false);
  const ended = status.state === "ended";
  const translating = status.state === "translating";
  const talking = translating || status.state === "connected";
  const done = settled || talking;

  useEffect(() => () => void roomRef.current?.disconnect(), []);

  const direct = !byLink && person?.connection === "on" ? `/talk?person=${person.id}` : null;
  useEffect(() => {
    if (direct) router.replace(direct);
  }, [direct, router]);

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
          return previous.state === "ended" ? previous : { state: "ended", outcome: previous.outcome };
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

  useEffect(() => {
    if (!call?.rings) return;
    const timer = setTimeout(() => setRangOut(true), RING_MS);
    return () => clearTimeout(timer);
  }, [call]);

  const ringing = Boolean(call?.rings) && !sent && !rangOut;
  const asking = status.state === "checking_me";
  const tab = asking && call ? t.freeTab(call.person) : null;
  useEffect(() => {
    if (!tab) return;
    const title = document.title;
    document.title = tab;
    return () => {
      document.title = title;
    };
  }, [tab]);

  const recorded = me?.styles.filter((one) => one.recorded) ?? [];
  const style =
    recorded.find((one) => one.style === (picked ?? person?.opening_style)) ?? recorded[0];
  const introducing = !me ? t.introducing : style ? t.introducingInYours : t.introducingInAi;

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
      const made = await api<Call>("/api/calls", {
        method: "POST",
        json: { person_id: person.id, confirmed },
      });
      setConfirming(false);
      if (status.outcome === "connected") setAsked(null); // it was for the last call
      setStatus(WAITING);
      setSettled(false);
      setCaption(null);
      setCopied(false);
      setSent(false);
      setRangOut(false);
      setCall(made);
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
          ? t.allowMicrophone
          : (limitReached(reason, words) ?? t.didntStart),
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

  async function sendAway() {
    if (!call) return;
    setBusy(true);
    setError(null);
    await talkWithoutAi(call.id).catch(() => setError(t.didntGoThrough));
    setBusy(false);
  }

  async function respond(join: boolean) {
    if (!call) return;
    setBusy(true);
    setError(null);
    try {
      // After the AI has told them to call 112, only while they are still on the line.
      const path =
        status.state === "help"
          ? `/api/help/${call.id}/join`
          : `/api/calls/${call.id}/${join ? "join" : "decline"}`;
      const response = await fetch(path, {
        method: "POST",
        headers: { "X-Host-Key": call.host_key },
      });
      if (!response.ok) throw new Error("the answer was not accepted");
      if (!join) return;
      roomRef.current = await joinCall(await response.json(), {
        onAi: setAiHere,
        // The room still says "Join?" for a moment, and later that they stopped or need help.
        onStatus: (next) => {
          if (next.state === "translating" || next.state === "connected") setStatus(next);
        },
        onCaption: setCaption,
        onEnd: () => {
          roomRef.current = null;
          setSettled(true);
          setStatus(({ outcome }) => ({ state: "ended", outcome: outcome ?? "connected" }));
        },
      });
      setStatus((now) =>
        now.state === "translating" ? now : { state: "connected", outcome: now.outcome },
      );
    } catch {
      setError(join ? t.couldntJoin : t.didntGoThrough);
    } finally {
      setBusy(false);
    }
  }

  if (!people || !person) {
    return (
      <main className="mx-auto flex w-full max-w-md flex-1 flex-col justify-center gap-4 px-6 py-14">
        {people ? (
          <>
            <p className="text-xl">{words.personGone}</p>
            <Link href="/people" className={secondary}>
              {words.backToPeople}
            </Link>
          </>
        ) : failed ? (
          <LoadFailed error={failed} onRetry={reloadAll} />
        ) : (
          <Loading />
        )}
      </main>
    );
  }

  const cannot = refused ?? person.cannot_ring;
  const name = call?.person ?? person.name;
  const [title, detail] =
    confirming && !cannot
      ? [t.callAnyway(person.name), notNow(person, words)]
      : !call
        ? [
            cannot ? t.cannotCall(name) : t.call(name),
            cannot ? words.whyNot[cannot] : person.is_practice
                ? t.practice
                : me?.can_ring_phones
                  ? t.appOrLink
                  : t.byLink,
          ]
        : asking
          ? [t.free(name)]
          : status.state === "waiting" && !person.is_practice
            ? sent
              ? [t.waitingToOpen(name), t.keepOpen]
              : ringing
                ? [t.phoneRinging, t.keepOpen]
                : [t.nowSend(name), t.comeBack]
            : describe(status, name, introducing, words);
  const opening = me && style && openingFor(style, me, person);
  const urgent = status.outcome === "emergency";
  const note = !talking
    ? detail
    : urgent
      ? t.emergencyTogether
      : translating
        ? t.translating
        : aiHere
          ? t.aiLeaving
          : t.aiLeft;
  const question = asked && questionFor(person, today, asked.step, words);
  const link = call ? new URL(`/call?in=${call.language}#${call.id}`, window.location.href).href : "";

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
            {Math.ceil(status.seconds_left ?? 0).toLocaleString(words.locale)}
          </p>
        )}
        {note && <p className="text-xl text-muted">{note}</p>}
        {translating && caption && (
          <p lang={langOf(caption)} className="border-l-4 border-accent pl-4 text-2xl">
            {caption}
          </p>
        )}
        {talking && !urgent && question && (
          <p className="text-xl">
            <span className="text-muted">{words.question.ask}</span>
            <br />
            <span className="font-semibold">{question}</span>
          </p>
        )}
        {error && <p className="text-xl text-danger">{error}</p>}
      </div>
      {call && ended && status.outcome === "companion" && (
        <RecapView key={call.id} callId={call.id} hostKey={call.host_key} person={call.person} />
      )}
      {call && ended && status.outcome === "connected" && question && (
        <TheirAnswer
          key={`answer-${call.id}`}
          person={person}
          question={question}
          guess={asked.guess}
          onSkip={() => setAsked(null)}
        />
      )}
      {call && ended && status.outcome === "connected" && !person.is_practice && (
        <OurTime key={`time-${call.id}`} person={person} />
      )}
      {call &&
        ended &&
        (status.outcome === "companion" || (status.outcome === "connected" && !question)) && (
          <KeepMoment key={`keep-${call.id}`} person={person} />
        )}

      {!call && !cannot && !person.is_practice && person.suits_now === null && (
        <p className="text-xl">{t.timesUnknown}</p>
      )}
      {(!call || ended) && person.is_practice && !person.stopped && me && (
        <PracticeLanguage practice={practice} offered={me.call_languages} disabled={busy} />
      )}
      {!call && !cannot && !confirming && me && !style && (
        <p className="text-xl">
          <Marked text={t.aiVoice}>
            {(record) => (
              <Link href="/voice" className="font-semibold underline underline-offset-4">
                {record}
              </Link>
            )}
          </Marked>
        </p>
      )}

      {/* Who, and one button. How to open and what to ask are a tap away. */}
      {!call && !cannot && !confirming && (opening || question) && (
        <div>
          {opening && (
            <Fold
              title={
                <>
                  {t.howToOpen}
                  <span className={`${hint} font-normal`}> · {words.styles[style.style]}</span>
                </>
              }
            >
              <fieldset className="flex flex-col gap-3">
                <legend className="sr-only">{t.howToOpen}</legend>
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
                      {words.styles[one.style]}
                    </label>
                  ))}
                </div>
                <p lang={htmlLang(opening.lang)} className="text-xl">
                  “{opening.text}”
                </p>
              </fieldset>
            </Fold>
          )}
          {question && (
            <Fold title={words.question.ask}>
              <AskThem
                question={question}
                guess={asked.guess}
                onGuess={(guess) => setAsked({ ...asked, guess })}
                onAnother={() => setAsked({ step: asked.step + 1, guess: "" })}
                onSkip={() => setAsked(null)}
              />
            </Fold>
          )}
        </div>
      )}

      <div className="flex flex-col gap-3">
        {confirming && !cannot && (
          <button type="button" onClick={() => ring(true)} disabled={busy} className={secondary}>
            {t.confirm}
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
                ? t.makeNewLink
                : t.makeLink
              : status.outcome === "companion"
                ? t.callNow
                : call
                  ? t.ringAgain
                  : t.ring}
          </button>
        )}
        {ringing && status.state === "waiting" && (
          <p className="text-lg text-muted">{t.ifNoAnswer}</p>
        )}
        {call && status.state === "waiting" && !person.is_practice && (
          <SendLink
            key={call.id}
            message={messageWithLink(call.language, call.person, Boolean(style))}
            language={call.language}
            link={link}
            note={words.linkMessage.hint}
            onSent={() => setSent(true)}
          />
        )}
        {call && status.state === "waiting" && person.is_practice && (
          <>
            <p className="text-lg text-muted">
              {t.openTheirSideFirst} <AnswerHint person={name} language={call.language} />{" "}
              {t.headphones}
            </p>
            <a href={link} target="_blank" rel="noreferrer" className={secondary}>
              {t.openTheirSide}
            </a>
            <button
              type="button"
              className={secondary}
              onClick={async () => {
                await navigator.clipboard.writeText(link);
                setCopied(true);
              }}
            >
              {copied ? words.copied : words.copyLink}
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
            {t.join}
          </button>
        )}
        {status.state === "help" && (
          <button type="button" onClick={() => respond(true)} disabled={busy} className={danger}>
            {words.help.join}
          </button>
        )}
        {asking && (
          <button
            type="button"
            onClick={() => respond(false)}
            disabled={busy}
            className={secondary}
          >
            {t.notNowButton}
          </button>
        )}
        {translating && (
          <button type="button" onClick={sendAway} disabled={busy} className={secondary}>
            {t.withoutJumbo}
          </button>
        )}
        {talking && (
          <button
            type="button"
            onClick={() => void roomRef.current?.disconnect()}
            className={danger}
          >
            {t.leave}
          </button>
        )}
        {(!call || ended) &&
          (inSetup ? (
            <button type="button" onClick={backToSetup} className={call ? secondary : quiet}>
              {call ? words.today.finishSetup : t.backToSetup}
            </button>
          ) : (
            <Link href="/" className={`${quiet} flex items-center justify-center`}>
              {t.backToToday}
            </Link>
          ))}
      </div>
    </main>
  );
}

"use client";

import { useEffect, useRef, useState } from "react";
import { LogoMark } from "@/components/logo/logo-mark";
import { ApiError, api, askForSound } from "@/lib/api";
import { isMicrophoneDenied } from "@/lib/call";
import type { CallLanguage } from "@/lib/call-languages";
import { useClip } from "@/lib/clip";
import { htmlLang } from "@/lib/languages";
import { type Recording, startRecording } from "@/lib/recorder";
import { CALL_PAGE, MESSAGE_PAGE } from "@/lib/to-them";
import { danger, primary, secondary } from "@/lib/ui";

const LONGEST_MS = 28_000; // as on every other recording that is written down

type Waiting = { user_name: string; can_answer: boolean };
type Understood = { text: string; emergency: boolean; stopped: boolean };
type Answer = "none" | "speaking" | "sending" | "sent";

/** The code sits after the # so that it never reaches a server log. */
const code = () => window.location.hash.slice(1);

/** For whoever got the message. They need no account, and the link says which language to use. */
export function MessageScreen({ language }: { language: CallLanguage }) {
  const t = MESSAGE_PAGE[language];
  const call = CALL_PAGE[language];
  const clip = useClip();
  const [waiting, setWaiting] = useState<Waiting | null>(null);
  /** Said instead of everything else: there is nothing more to do here. */
  const [over, setOver] = useState<string | null>(null);
  const [problem, setProblem] = useState<string | null>(null);
  const [answer, setAnswer] = useState<Answer>("none");
  const [understood, setUnderstood] = useState<Understood | null>(null);
  const recording = useRef<Recording | null>(null);

  useEffect(() => {
    let active = true;
    api<Waiting>("/api/messages/open", { method: "POST", json: { code: code() } }).then(
      (found) => active && setWaiting(found),
      (error) => active && setOver(whatHappened(error)),
    );
    return () => {
      active = false;
      recording.current?.cancel();
    };
    // Once for each link: opening it again is a new page.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  function whatHappened(error: unknown) {
    if (!(error instanceof ApiError)) return t.failed;
    if (error.status === 409 && error.detail === "stopped") return call.stopped;
    return [404, 409, 422].includes(error.status) ? t.expired : t.failed;
  }

  async function listen() {
    setProblem(null);
    try {
      await clip.play(async () => (await askForSound("/api/messages/listen", { code: code() })).url);
    } catch (error) {
      if (error instanceof ApiError && [404, 409].includes(error.status)) {
        setOver(whatHappened(error));
      } else setProblem(t.failed);
    }
  }

  async function speak() {
    clip.stop(); // or the microphone would hear the message
    setProblem(null);
    let timer: ReturnType<typeof setTimeout> | undefined;
    try {
      const current = await startRecording();
      recording.current = current;
      setAnswer("speaking");
      timer = setTimeout(current.stop, LONGEST_MS);
      const said = await current.done;
      if (!said) return; // they left the page
      setAnswer("sending");
      const response = await fetch("/api/messages/answer", {
        method: "POST",
        body: said,
        headers: { "X-Code": code() },
      });
      if (!response.ok) {
        const found = await response.json().catch(() => null);
        throw new ApiError(response.status, found?.detail, found?.code);
      }
      setUnderstood(await response.json());
      setAnswer("sent");
    } catch (error) {
      setAnswer("none");
      const silent = error instanceof ApiError && error.code === "silent";
      if (isMicrophoneDenied(error)) setProblem(call.blocked);
      else if (error instanceof ApiError && error.status === 409) setOver(whatHappened(error));
      else setProblem(silent ? t.silent : t.failed);
    } finally {
      clearTimeout(timer);
      recording.current = null;
    }
  }

  const user = waiting?.user_name ?? "";
  const emergency = understood?.emergency;
  const headline = emergency
    ? call.callNow112
    : understood?.stopped
      ? call.stopped
      : over
        ? over
        : !waiting
          ? null
          : answer === "sent"
            ? t.sent(user)
            : answer === "speaking"
              ? t.speaking
              : clip.state === "playing"
                ? t.listening
                : t.ready(user);
  const quietNow = over || understood?.stopped || emergency;

  return (
    <main
      lang={htmlLang(language)}
      className="mx-auto flex w-full max-w-md flex-1 flex-col items-center justify-between gap-8 px-6 py-14 text-center"
    >
      <div className="flex flex-1 flex-col justify-center gap-4">
        {!emergency && <LogoMark className="mb-4 size-36 self-center" />}
        <h1 aria-live="polite" className="text-4xl leading-snug font-semibold text-balance">
          {headline}
        </h1>
        {waiting && !quietNow && answer === "none" && (
          <p className="text-2xl text-muted">{clip.heard ? t.answerAbout(user) : t.about(user)}</p>
        )}
        {understood && !emergency && !understood.stopped && (
          <p className="text-2xl text-muted">
            {t.youSaid}: {understood.text}
          </p>
        )}
        {problem && (
          <p role="alert" className="text-2xl text-danger">
            {problem}
          </p>
        )}
      </div>
      {emergency ? (
        <a href="tel:112" className={danger}>
          {call.call112}
        </a>
      ) : (
        waiting &&
        !quietNow && (
          <div className="flex w-full flex-col gap-4">
            {answer === "speaking" ? (
              <button type="button" className={danger} onClick={() => recording.current?.stop()}>
                {t.done}
              </button>
            ) : (
              <>
                {clip.heard && waiting.can_answer && answer !== "sent" && (
                  <button
                    type="button"
                    disabled={answer === "sending"}
                    className={primary}
                    onClick={speak}
                  >
                    {answer === "sending" ? t.sending : t.answer}
                  </button>
                )}
                <button
                  type="button"
                  disabled={answer === "sending" || ["loading", "playing"].includes(clip.state)}
                  className={clip.heard ? `${secondary} min-h-16 text-2xl` : primary}
                  onClick={listen}
                >
                  {clip.heard ? t.again : t.listen}
                </button>
              </>
            )}
          </div>
        )
      )}
    </main>
  );
}

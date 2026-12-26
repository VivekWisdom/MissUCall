"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { LoadFailed } from "@/components/load-failed";
import { GoodToday } from "@/components/good-today";
import { Hello } from "@/components/hello";
import { Loading } from "@/components/loading";
import { NotificationOffer } from "@/components/notifications";
import { OtherCalls } from "@/components/other-calls";
import { Answers } from "@/components/voice-message";
import { useWords } from "@/components/screens";
import { api, useLoad } from "@/lib/api";
import { type Entry, whenText } from "@/lib/calendar";
import { langOf } from "@/lib/languages";
import type { Person } from "@/lib/people";
import { danger, hint, primary, quiet, secondary, title } from "@/lib/ui";
import type { Words } from "@/lib/words";

type Suggestion = {
  person: Person;
  reason: "emergency" | "low" | "asked" | "chatted" | "overdue" | "never";
  better_time: string | null;
  question: string | null;
};
type Today = {
  suggestion: Suggestion | null;
  next_up: { name: string; in_days: number } | null;
  /** The user's own, for today. */
  reminders: Entry[];
  setup: "open" | "paused" | "done";
};

const REFRESH_MS = 30_000; // an emergency on a call shows up here too

function because({ person, reason, better_time }: Suggestion, { today: t }: Words) {
  const since = person.days_since ? t.since(person.days_since) : "";
  switch (reason) {
    case "emergency":
      return t.emergency;
    case "low":
      return `${since} ${t.low}`.trim();
    case "asked":
      return t.asked(better_time ?? "");
    case "chatted":
      return `${since} ${t.chatted}`.trim();
    case "overdue":
      return t.since(person.days_since ?? 0);
    case "never":
      return person.is_practice ? t.neverPractice : t.never;
  }
}

export function TodayScreen() {
  const words = useWords();
  const t = words.today;
  const { data, failed, reload } = useLoad<Today>("/api/today");
  const [calling, setCalling] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(false);
  const router = useRouter();
  const settingUp = data?.setup === "open" && data.suggestion?.reason !== "emergency";

  useEffect(() => {
    if (settingUp) router.replace("/setup");
  }, [settingUp, router]);

  useEffect(() => {
    const timer = setInterval(reload, REFRESH_MS);
    window.addEventListener("focus", reload);
    return () => {
      clearInterval(timer);
      window.removeEventListener("focus", reload);
    };
  }, [reload]);

  if (!data) return failed ? <LoadFailed error={failed} onRetry={reload} /> : <Loading />;

  if (settingUp) return <Loading />;

  const { suggestion, next_up } = data;
  const unfinished = data.setup === "paused" && (
    <Link
      href="/setup"
      className="rounded-2xl border-2 border-foreground/20 px-5 py-4 text-xl font-semibold"
    >
      {t.finishSetup}
    </Link>
  );
  const planned = data.reminders.length > 0 && (
    <ul className="flex flex-col gap-2 rounded-2xl border-2 border-foreground/20 px-5 py-4">
      {data.reminders.map((entry) => (
        <li key={entry.reminder?.id} className="text-xl">
          <span className="font-semibold">{entry.name}</span>
          {whenText(entry, words) && (
            <span className="text-muted"> · {whenText(entry, words)}</span>
          )}
          {entry.reminder?.note && <p>{entry.reminder.note}</p>}
        </li>
      ))}
    </ul>
  );
  if (!suggestion) {
    return (
      <div className="flex flex-1 flex-col justify-center gap-4">
        <Hello />
        <OtherCalls>
          <Answers />
          <h1 className={title}>{t.caughtUp}</h1>
          {next_up && (
            <p className="text-xl text-muted">{t.nextUp(next_up.name, next_up.in_days)}</p>
          )}
          <Link href="/people" className={quiet}>
            {t.callAnyway}
          </Link>
          {planned}
        </OtherCalls>
        {data.setup === "done" && <NotificationOffer />}
        {unfinished}
      </div>
    );
  }

  const { person, question } = suggestion;
  const urgent = suggestion.reason === "emergency";

  async function send(action: "talked" | "not-today") {
    setBusy(true);
    setError(false);
    try {
      await api(`/api/people/${person.id}/${action}`, { method: "POST" });
      setCalling(false);
      reload();
    } catch {
      setError(true);
    } finally {
      setBusy(false);
    }
  }

  const who = (
    <>
      <div className="flex flex-1 flex-col justify-center gap-4" aria-live="polite">
        <h1 className={`${title} ${urgent ? "text-danger" : ""}`}>
          {calling
            ? t.didYouTalk(person.name)
            : urgent
              ? t.mayNeedHelp(person.name)
              : t.call(person.name)}
        </h1>
        <p className="text-2xl">
          {calling ? t.callThem : because(suggestion, words)}
        </p>
        {person.is_practice && suggestion.reason !== "never" && !calling && (
          <p className={hint}>{t.practice}</p>
        )}
        {error && <p className="text-xl text-danger">{words.didntSave}</p>}
      </div>

      {calling ? (
        <div className="flex flex-col gap-3">
          <button type="button" disabled={busy} onClick={() => send("talked")} className={primary}>
            {t.weTalked}
          </button>
          <button type="button" onClick={() => setCalling(false)} className={secondary}>
            {t.noAnswer}
          </button>
        </div>
      ) : (
        <div className="flex flex-col gap-3">
          <button
            type="button"
            onClick={() => setCalling(true)}
            className={urgent ? danger : primary}
          >
            {t.callMyself}
          </button>
          {!urgent &&
            (person.cannot_ring ? (
              <p className={`${hint} py-2 text-center`}>
                {words.whyNot[person.cannot_ring]}{" "}
                {(person.cannot_ring === "no_consent" ||
                  person.cannot_ring === "may_have_stopped") && (
                  <Link href={`/people/${person.id}`} className="underline underline-offset-4">
                    {t.noteTheirYes}
                  </Link>
                )}
              </p>
            ) : (
              <Link href={`/ring?person=${person.id}`} className={secondary}>
                {person.is_practice ? words.practiceCall : words.sendLink}
              </Link>
            ))}
          {person.is_practice ? (
            <Link href="/people/new" className={`${quiet} flex items-center justify-center`}>
              {t.addReal}
            </Link>
          ) : (
            !urgent && (
              <button
                type="button"
                disabled={busy}
                onClick={() => send("not-today")}
                className={quiet}
              >
                {t.notToday}
              </button>
            )
          )}
        </div>
      )}
      {/* Below the buttons, so that they are in view without scrolling. */}
      {((question && !urgent) || (!calling && !urgent && !person.is_practice)) && (
        <div className="flex flex-col gap-4">
          {question && !urgent && (
            <div className="border-l-4 border-accent pl-4">
              <p lang={langOf(question)} className="text-2xl font-semibold">
                {question}
              </p>
              {words.translated && <p className={hint}>{words.translated}</p>}
            </div>
          )}
          {!calling && !urgent && !person.is_practice && <GoodToday person={person} />}
        </div>
      )}
    </>
  );

  return (
    <>
      {!urgent && <Hello />}
      <OtherCalls urgentChild={urgent}>
        {/* Someone who may need help comes before what others answered. */}
        {!urgent && <Answers />}
        {who}
        {urgent && <Answers />}
      </OtherCalls>
      {!urgent && planned}
      {!urgent && data.setup === "done" && <NotificationOffer />}
      {!urgent && unfinished}
    </>
  );
}

"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { LoadFailed } from "@/components/load-failed";
import { ApiError, api, useLoad } from "@/lib/api";
import { type Person, WHY_NOT } from "@/lib/people";
import { danger, hint, primary, quiet, secondary, title } from "@/lib/ui";

type Suggestion = {
  person: Person;
  reason: "emergency" | "low" | "asked" | "chatted" | "overdue" | "never";
  better_time: string | null;
  question: string | null;
};
type Today = {
  suggestion: Suggestion | null;
  next_up: { name: string; in_days: number } | null;
  setup: "open" | "paused" | "done";
};

const REFRESH_MS = 30_000; // an emergency on a call shows up here too

function days(count: number) {
  return count === 1 ? "It’s been a day." : `It’s been ${count} days.`;
}

function because({ person, reason, better_time }: Suggestion) {
  const since = person.days_since ? `${days(person.days_since)} ` : "";
  switch (reason) {
    case "emergency":
      return "They described an emergency on their last call, and were told to call 112.";
    case "low":
      return `${since}They seemed low on their last two calls.`;
    case "asked":
      return `They were busy last time. A better time, they said: “${better_time}”`;
    case "chatted":
      return `${since}They’ve talked to Meera since, but not to you.`;
    case "overdue":
      return days(person.days_since ?? 0);
    case "never":
      return person.is_practice
        ? "This is a practice person. You play both sides, so nobody is really called."
        : "You haven’t noted a talk with them yet.";
  }
}

export function TodayScreen() {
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

  // A space can also expire while the page is open.
  const expired = failed instanceof ApiError && failed.status === 401;
  if (!data || expired) return failed ? <LoadFailed error={failed} onRetry={reload} /> : <p className={hint}>Loading…</p>;

  if (settingUp) return <p className={hint}>Loading…</p>;

  const { suggestion, next_up } = data;
  const unfinished = data.setup === "paused" && (
    <Link
      href="/setup"
      className="rounded-2xl border-2 border-foreground/20 px-5 py-4 text-xl font-semibold"
    >
      Finish setting up
    </Link>
  );
  if (!suggestion) {
    return (
      <div className="flex flex-1 flex-col justify-center gap-4">
        {unfinished}
        <h1 className={title}>You’re all caught up</h1>
        {next_up && (
          <p className="text-xl text-muted">
            Next is {next_up.name}, {next_up.in_days === 1 ? "tomorrow" : `in ${next_up.in_days} days`}.
          </p>
        )}
        <Link href="/people" className={quiet}>
          Call someone anyway
        </Link>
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

  return (
    <>
      {!urgent && unfinished}
      <div className="flex flex-1 flex-col justify-center gap-4" aria-live="polite">
        <h1 className={`${title} ${urgent ? "text-danger" : ""}`}>
          {calling
            ? `Did you talk to ${person.name}?`
            : urgent
              ? `${person.name} may need help`
              : `Call ${person.name}`}
        </h1>
        <p className="text-2xl">
          {calling ? "Call them on your phone, then come back here." : because(suggestion)}
        </p>
        {question && !urgent && (
          <p className="border-l-4 border-accent pl-4 text-2xl font-semibold">{question}</p>
        )}
        {!calling && !urgent && person.good_time !== "any" && (
          <p className={hint}>The {person.good_time} usually suits them.</p>
        )}
        {person.is_practice && suggestion.reason !== "never" && !calling && (
          <p className={hint}>This is a practice person. You play both sides.</p>
        )}
        {error && <p className="text-xl text-danger">That didn’t save. Try again.</p>}
      </div>

      {calling ? (
        <div className="flex flex-col gap-3">
          <button type="button" disabled={busy} onClick={() => send("talked")} className={primary}>
            Yes, we talked
          </button>
          <button type="button" onClick={() => setCalling(false)} className={secondary}>
            Couldn’t reach them
          </button>
        </div>
      ) : (
        <div className="flex flex-col gap-3">
          <button
            type="button"
            onClick={() => setCalling(true)}
            className={urgent ? danger : primary}
          >
            I’ll call them myself
          </button>
          {!urgent &&
            (person.cannot_ring ? (
              <p className={`${hint} py-2 text-center`}>
                {WHY_NOT[person.cannot_ring]}{" "}
                {person.cannot_ring === "no_consent" && (
                  <Link href={`/people/${person.id}`} className="underline underline-offset-4">
                    Note their yes
                  </Link>
                )}
              </p>
            ) : (
              <Link href={`/ring?person=${person.id}`} className={secondary}>
                {person.is_practice ? "Start a practice call" : "Send them a call link"}
              </Link>
            ))}
          {person.is_practice ? (
            <Link href="/people/new" className={`${quiet} flex items-center justify-center`}>
              Add someone real
            </Link>
          ) : (
            !urgent && (
              <button
                type="button"
                disabled={busy}
                onClick={() => send("not-today")}
                className={quiet}
              >
                Not today
              </button>
            )
          )}
        </div>
      )}
    </>
  );
}

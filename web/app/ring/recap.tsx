"use client";

import { useEffect, useState } from "react";

type Mood = "bright" | "okay" | "low" | "not_sure";

type Recap = {
  state: "none" | "writing" | "ready" | "failed";
  mood: Mood | null;
  mood_reason: string | null;
  notes: { kind: "story" | "fact" | "plan" | "message"; text: string }[];
  question: string | null;
  suggested_at: string | null;
  trend: Mood[];
  call_today: boolean;
};

const POLL_MS = 1000;
const GIVE_UP_MS = 60_000;
const MOOD: Record<Mood, string> = {
  bright: "Bright",
  okay: "Okay",
  low: "Low",
  not_sure: "Not sure",
};

function when(iso: string) {
  const date = new Date(iso);
  const midnight = new Date().setHours(0, 0, 0, 0);
  const days = Math.floor((date.getTime() - midnight) / 86_400_000);
  const day =
    days === 0
      ? "Today"
      : days === 1
        ? "Tomorrow"
        : date.toLocaleDateString("en-IN", { weekday: "long", day: "numeric", month: "long" });
  return `${day} at ${date.toLocaleTimeString("en-IN", { hour: "numeric", minute: "2-digit" })}`;
}

type Props = { callId: string; hostKey: string; person: string };

/** What the user is told after the companion's chat. */
export function RecapView({ callId, hostKey, person }: Props) {
  const [recap, setRecap] = useState<Recap | null>(null);
  const [gaveUp, setGaveUp] = useState(false);

  useEffect(() => {
    let timer: ReturnType<typeof setTimeout>;
    let active = true;
    const started = Date.now();
    const poll = async () => {
      try {
        const response = await fetch(`/api/calls/${callId}/recap`, {
          headers: { "X-Host-Key": hostKey },
        });
        const found: Recap | null = response.ok ? await response.json() : null;
        if (!active) return;
        if (found?.state === "ready" || found?.state === "failed") return setRecap(found);
      } catch {
        // Try again on the next turn.
      }
      if (!active) return;
      if (Date.now() - started > GIVE_UP_MS) return setGaveUp(true);
      timer = setTimeout(poll, POLL_MS);
    };
    void poll();
    return () => {
      active = false;
      clearTimeout(timer);
    };
  }, [callId, hostKey]);

  if (gaveUp || recap?.state === "failed") {
    return <p className="text-xl text-muted">The recap couldn’t be written this time.</p>;
  }
  if (!recap) return <p className="text-xl text-muted">Writing your recap…</p>;

  const messages = recap.notes.filter((note) => note.kind === "message");
  // The mood already shows these as its reason.
  const others = recap.notes.filter(
    (note) => note.kind !== "message" && !recap.mood_reason?.includes(note.text),
  );
  const empty = !recap.notes.length && !recap.mood;
  const heading = "text-lg font-semibold text-muted";

  return (
    <div className="flex flex-col gap-7">
      {empty && <p className="text-xl">They’d like to tell you about it themselves.</p>}
      {recap.call_today && (
        <p className="text-xl font-semibold text-accent">
          {person} sounded low on the last two calls. Try to call today.
        </p>
      )}
      {recap.mood && (
        <section>
          <h2 className={heading}>Mood, from their words</h2>
          <p className="text-3xl font-semibold">{MOOD[recap.mood]}</p>
          <p className="text-xl">{recap.mood_reason}</p>
          {recap.trend.length > 0 && (
            <p className="mt-1 text-lg text-muted">
              Lately: {recap.trend.map((mood) => MOOD[mood].toLowerCase()).join(", then ")}
            </p>
          )}
        </section>
      )}
      {messages.length > 0 && (
        <section>
          <h2 className={heading}>A message for you</h2>
          {messages.map((note) => (
            <p key={note.text} className="text-xl">
              {note.text}
            </p>
          ))}
        </section>
      )}
      {others.length > 0 && (
        <section>
          <h2 className={heading}>What they shared</h2>
          <ul className="flex flex-col gap-2 text-xl">
            {others.map((note) => (
              <li key={note.text}>{note.text}</li>
            ))}
          </ul>
        </section>
      )}
      {recap.question && (
        <section>
          <h2 className={heading}>Next time</h2>
          <p className="text-xl">{recap.question}</p>
        </section>
      )}
      {recap.suggested_at && (
        <section>
          <h2 className={heading}>A good time to call</h2>
          <p className="text-xl">{when(recap.suggested_at)}</p>
        </section>
      )}
    </div>
  );
}

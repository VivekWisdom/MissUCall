"use client";

import { useEffect, useState } from "react";
import { api, useLoad } from "@/lib/api";
import { langOf } from "@/lib/languages";
import type { Me } from "@/lib/people";
import { clockIn, dayAndMonth, ownZone } from "@/lib/times";
import { hint, quiet } from "@/lib/ui";
import { useWords } from "./screens";

type OtherCall = {
  id: string;
  created_at: string;
  phone_ending: string;
  urgent: boolean;
  state: "none" | "writing" | "ready" | "failed";
  notes: string[];
};

const REFRESH_MS = 30_000; // an emergency shows up here too

/** Calls that Jumbo took from numbers that aren't on the user's list. */
export function OtherCalls() {
  const { data: me } = useLoad<Me>("/api/me");
  return me?.has_line ? <List /> : null;
}

function List() {
  const words = useWords();
  const t = words.line;
  const { data: calls, failed, reload } = useLoad<OtherCall[]>("/api/line/calls");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(false);

  useEffect(() => {
    const timer = setInterval(reload, REFRESH_MS);
    window.addEventListener("focus", reload);
    return () => {
      clearInterval(timer);
      window.removeEventListener("focus", reload);
    };
  }, [reload]);

  async function forget(id: string) {
    setBusy(true);
    setError(false);
    try {
      await api(`/api/line/calls/${id}`, { method: "DELETE" });
      reload();
    } catch {
      setError(true);
    } finally {
      setBusy(false);
    }
  }

  function said({ state, notes }: OtherCall) {
    if (state === "writing") return <p className="text-xl">{t.writing}</p>;
    if (state === "failed") return <p className="text-xl">{t.failed}</p>;
    if (!notes.length) return <p className="text-xl">{t.nothing}</p>;
    return (
      <ul className="flex flex-col gap-2 text-xl">
        {notes.map((note) => (
          <li key={note} lang={langOf(note)}>
            {note}
          </li>
        ))}
      </ul>
    );
  }

  if (!calls) return failed ? <p className="text-xl text-danger">{words.loadFailed}</p> : null;
  if (!calls.length) return null;
  const urgentFirst = [...calls].sort((a, b) => Number(b.urgent) - Number(a.urgent));

  return (
    <section className="rounded-2xl border-2 border-foreground/20 px-5 py-4">
      <h2 className="text-xl font-semibold">{t.others}</h2>
      {error && (
        <p role="alert" className="text-xl text-danger">
          {words.didntSave}
        </p>
      )}
      {urgentFirst.map((call, index) => {
        const at = new Date(call.created_at);
        return (
          <details
            key={call.id}
            open={index === 0 || call.urgent}
            className="border-t border-foreground/10 py-2 first-of-type:mt-3"
          >
            <summary className="min-h-12 cursor-pointer py-2 text-xl">
              <span className={call.urgent ? "font-semibold text-danger" : "font-semibold"}>
                {call.urgent
                  ? t.urgent
                  : call.phone_ending
                    ? t.ending(call.phone_ending)
                    : t.hidden}
              </span>
              <span className={`block ${hint}`}>
                {dayAndMonth(at, words)}, {clockIn(ownZone(), at, words)}
              </span>
            </summary>
            <div className="flex flex-col items-start gap-2 pb-2">
              {call.urgent ? (
                <>
                  <p className="text-xl">{t.emergency}</p>
                  {call.phone_ending && <p className="text-xl">{t.ending(call.phone_ending)}</p>}
                </>
              ) : (
                said(call)
              )}
              <button
                type="button"
                disabled={busy}
                className={quiet}
                onClick={() => forget(call.id)}
              >
                {t.remove}
              </button>
            </div>
          </details>
        );
      })}
    </section>
  );
}

"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { api, useLoad } from "@/lib/api";
import { langOf } from "@/lib/languages";
import type { Me } from "@/lib/people";
import { clockIn, dayAndMonth, ownZone } from "@/lib/times";
import { hint, quiet, secondary } from "@/lib/ui";
import { Fold } from "./fold";
import { useWords } from "./screens";

type OtherCall = {
  id: string;
  created_at: string;
  phone_ending: string;
  urgent: boolean;
  state: "none" | "writing" | "ready" | "failed";
  notes: string[];
  /** Only for someone on the user's list. */
  person_id: number | null;
  name: string | null;
  may_have_stopped: boolean;
  /** They have an account too, and can be rung back. */
  connected: boolean;
};

const REFRESH_MS = 30_000; // an emergency shows up here too

type Around = {
  /** Who to call. It goes between the people who rang and the calls from other numbers. */
  children: React.ReactNode;
  /** Who to call is someone who may need help, so it comes before the other calls. */
  urgentChild?: boolean;
};

/**
 * Calls that the AI took on the phone. Emergencies first and open, then who rang from the user's
 * people, a line each, and the calls from other numbers as one line at the end.
 */
export function OtherCalls(props: Around) {
  const { data: me } = useLoad<Me>("/api/me");
  return me?.has_line || me?.signed_in ? <List {...props} /> : props.children;
}

function List({ children, urgentChild }: Around) {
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

  function said({ state, notes, connected, name }: OtherCall) {
    if (state === "none" && connected && name) {
      return <p className="text-xl">{words.account.missed(name)}</p>;
    }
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

  const urgent = calls?.filter((call) => call.urgent) ?? [];
  const known = calls?.filter((call) => !call.urgent && call.name) ?? [];
  const others = calls?.filter((call) => !call.urgent && !call.name) ?? [];
  const box = "rounded-2xl border-2 border-foreground/20 px-5 py-4";

  function from(call: OtherCall) {
    if (call.name) return call.urgent ? `${call.name} · ${t.urgent}` : call.name;
    if (call.urgent) return t.urgent;
    return call.phone_ending ? t.ending(call.phone_ending) : t.hidden;
  }

  function show(call: OtherCall) {
    const at = new Date(call.created_at);
    return (
      <details
        key={call.id}
        open={call.urgent}
        className="border-t border-foreground/10 py-1 first-of-type:mt-2"
      >
        <summary className="min-h-12 cursor-pointer py-2 text-xl">
          <span className={call.urgent ? "font-semibold text-danger" : "font-semibold"}>
            {from(call)}
          </span>
          <span className={hint}>
            {" · "}
            {dayAndMonth(at, words)}, {clockIn(ownZone(), at, words)}
          </span>
          {/* Never folded away. */}
          {call.may_have_stopped && (
            <span className="block text-danger">{words.whyNot.may_have_stopped}</span>
          )}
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
          {call.connected && (
            <Link href={`/talk?person=${call.person_id}`} className={secondary}>
              {words.account.callBack}
            </Link>
          )}
          {call.name ? (
            <Link href={`/people/${call.person_id}`} className={`${quiet} flex items-center`}>
              {words.setupReady.see(call.name)}
            </Link>
          ) : (
            <button type="button" disabled={busy} className={quiet} onClick={() => forget(call.id)}>
              {t.remove}
            </button>
          )}
        </div>
      </details>
    );
  }

  const failure = error && (
    <p role="alert" className="text-xl text-danger">
      {words.didntSave}
    </p>
  );
  const rang = known.length > 0 && (
    <section className={box}>
      <h2 className="text-xl font-semibold">{t.rang}</h2>
      {known.map(show)}
    </section>
  );
  return (
    <>
      {!calls && failed && <p className="text-xl text-danger">{words.loadFailed}</p>}
      {urgent.length > 0 && (
        <section data-urgent className="rounded-2xl border-2 border-danger px-5 py-2">{urgent.map(show)}</section>
      )}
      {failure}
      {urgentChild && children}
      {rang}
      {!urgentChild && children}
      {others.length > 0 && (
        <Fold title={`${t.others} (${others.length})`}>
          <div>{others.map(show)}</div>
        </Fold>
      )}
    </>
  );
}

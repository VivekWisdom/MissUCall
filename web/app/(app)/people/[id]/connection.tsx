"use client";

import Link from "next/link";
import { useState } from "react";
import { SendLink } from "@/app/ring/send-link";
import { Confirm } from "@/components/confirm";
import { useWords } from "@/components/screens";
import { api, explain, useLoad } from "@/lib/api";
import type { Me, Person } from "@/lib/people";
import { ownZone } from "@/lib/times";
import { messageToConnect } from "@/lib/to-them";
import { heading, hint, quiet, secondary } from "@/lib/ui";

type Props = { person: Person; onDone: () => void };

/** For two people with an account each. Only accepting an invitation connects them. */
export function Connection({ person, onDone }: Props) {
  const words = useWords();
  const t = words.account;
  const { data: me } = useLoad<Me>("/api/me");
  const [busy, setBusy] = useState(false);
  const [failed, setFailed] = useState(false);
  const { connection, name } = person;

  async function end() {
    setBusy(true);
    setFailed(false);
    try {
      await api(`/api/people/${person.id}/connection`, { method: "DELETE" });
      onDone();
    } catch {
      setFailed(true);
    } finally {
      setBusy(false);
    }
  }

  const stopped = person.may_have_stopped || (person.stopped && connection === "none");
  if (!me?.signed_in || person.is_practice || !person.is_adult || stopped) return null;
  return (
    <section className="flex flex-col gap-4">
      <h2 className={heading}>{t.together}</h2>
      {connection === "on" ? (
        <>
          <p className="text-xl">{t.connected(name)}</p>
          <Confirm
            ask={t.end}
            warning={t.endWarning(name)}
            confirm={t.endYes}
            busy={busy}
            onConfirm={end}
          />
          {failed && (
            <p role="alert" className="text-xl text-danger">
              {words.didntSave}
            </p>
          )}
        </>
      ) : (
        <>
          <p className="text-xl">
            {connection === "ended" ? t.apart(name) : t.togetherAbout(name)}
          </p>
          <Invite person={person} me={me} />
        </>
      )}
    </section>
  );
}

function Invite({ person, me }: { person: Person; me: Me }) {
  const words = useWords();
  const t = words.account;
  const [adult, setAdult] = useState(false);
  const [link, setLink] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [failed, setFailed] = useState<unknown>(null);

  async function make() {
    setBusy(true);
    setFailed(null);
    try {
      const { code } = await api<{ code: string }>(`/api/people/${person.id}/connect`, {
        method: "POST",
        json: { adult, timezone: ownZone() },
      });
      // After the # so that it never reaches a server log.
      setLink(new URL(`/connect#${code}`, window.location.href).href);
    } catch (reason) {
      setFailed(reason);
    } finally {
      setBusy(false);
    }
  }

  if (link) {
    return (
      <SendLink
        message={messageToConnect(person.language, person.name)}
        language={person.language}
        link={link}
        note={t.inviteHint}
      />
    );
  }
  return (
    <>
      <p className={hint}>
        {t.theySee(me.name)}{" "}
        <Link href="/voice" className={quiet}>
          {words.calendar.change}
        </Link>
      </p>
      <Adult on={adult} onChange={setAdult} />
      {failed !== null && (
        <p role="alert" className="text-xl text-danger">
          {explain(failed, words.welcome.failed, words)}
        </p>
      )}
      <button type="button" disabled={busy || !adult} className={secondary} onClick={make}>
        {busy ? words.oneMoment : t.invite}
      </button>
    </>
  );
}

/** An account is for people of 18 and over, and only they can say so. */
export function Adult({ on, onChange }: { on: boolean; onChange: (on: boolean) => void }) {
  return (
    <label className="flex min-h-12 cursor-pointer items-center gap-4 text-xl">
      <input
        type="checkbox"
        checked={on}
        onChange={(event) => onChange(event.target.checked)}
        className="size-6 shrink-0 accent-accent"
      />
      {useWords().account.adult}
    </label>
  );
}

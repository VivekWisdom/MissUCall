"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { Adult } from "@/app/(app)/people/[id]/connection";
import { Choice } from "@/components/choice";
import { GoogleSignIn } from "@/components/keep-space";
import { LoadFailed } from "@/components/load-failed";
import { Loading } from "@/components/loading";
import { Wordmark } from "@/components/logo/wordmark";
import { LanguageChoice, useWords } from "@/components/screens";
import { ApiError, api, explain } from "@/lib/api";
import { type Me, type Person, RELATIONS, relationName } from "@/lib/people";
import { ownZone } from "@/lib/times";
import { primary, secondary, title } from "@/lib/ui";

const KEPT = "connect"; // the code, while they are at Google
type Found = { name: string; state: "open" | "own" | "already"; knows: boolean };
type Loaded = { code: string; found: Found | null; me: Me | null; people: Person[] };

/** The code is after the # in the link. It stays in this tab, and goes once it has been used. */
function theCode() {
  const code = window.location.hash.slice(1);
  if (!code) return sessionStorage.getItem(KEPT) ?? "";
  sessionStorage.setItem(KEPT, code);
  window.history.replaceState(null, "", window.location.pathname + window.location.search);
  return code;
}

async function load(): Promise<Loaded> {
  const code = theCode();
  const me = await api<Me>("/api/me").catch((error) => {
    if (error instanceof ApiError && error.status === 401) return null;
    throw error;
  });
  const people = me?.signed_in ? await api<Person[]>("/api/people") : [];
  const found = await api<Found>("/api/connect/look", { method: "POST", json: { code } }).catch(
    (error) => {
      if (error instanceof ApiError && [404, 422].includes(error.status)) return null;
      throw error;
    },
  );
  return { code, found, me, people };
}

export function ConnectScreen() {
  const words = useWords();
  const t = words.account;
  const [loaded, setLoaded] = useState<Loaded | null>(null);
  const [failed, setFailed] = useState(false);
  const [turn, setTurn] = useState(0);

  useEffect(() => {
    let active = true;
    load().then(
      (found) => active && setLoaded(found),
      () => active && setFailed(true),
    );
    return () => {
      active = false;
    };
  }, [turn]);

  if (!loaded) {
    if (!failed) return <Loading />;
    const again = () => {
      setFailed(false);
      setTurn(turn + 1);
    };
    return <LoadFailed error onRetry={again} />;
  }
  const { found, me } = loaded;
  return (
    <>
      <Wordmark className="h-14 self-center" />
      <LanguageChoice withoutSpace={!me} />
      {found?.state === "open" ? (
        <>
          <header className="flex flex-col gap-3">
            <h1 className={title}>{t.wants(found.name)}</h1>
            <p className="text-xl">{t.means}</p>
          </header>
          {me?.signed_in ? (
            <Accept {...loaded} found={found} />
          ) : (
            <section className="flex flex-col gap-4">
              <p className="text-xl">{t.signIn}</p>
              <GoogleSignIn to="connect" className={primary} />
            </section>
          )}
        </>
      ) : (
        <div className="flex flex-1 flex-col justify-center gap-6">
          <p className="text-2xl">{found ? t[found.state] : t.gone}</p>
          {me && (
            <Link href="/people" className={secondary}>
              {words.backToPeople}
            </Link>
          )}
        </div>
      )}
    </>
  );
}

const NEW = "new";

/** They choose who this is to them. What the sender wrote about them is never shown. */
function Accept({ code, found, people }: Loaded & { found: Found }) {
  const router = useRouter();
  const words = useWords();
  const t = words.account;
  // Only people whom an account could belong to.
  const listed = people.filter(
    (one) =>
      !one.is_practice &&
      one.is_adult &&
      one.connection === "none" &&
      !one.stopped &&
      !one.may_have_stopped,
  );
  const [who, setWho] = useState(listed.length ? "" : NEW);
  const [relation, setRelation] = useState("");
  const [adult, setAdult] = useState(false);
  const [busy, setBusy] = useState(false);
  const [failed, setFailed] = useState<unknown>(null);

  async function accept(event: React.FormEvent) {
    event.preventDefault();
    setBusy(true);
    setFailed(null);
    const them = found.knows ? {} : who === NEW ? { relation } : { person_id: Number(who) };
    try {
      const made = await api<{ person_id: number }>("/api/connect/accept", {
        method: "POST",
        json: { code, agreed: true, adult, timezone: ownZone(), ...them },
      });
      sessionStorage.removeItem(KEPT);
      router.replace(`/people/${made.person_id}`);
    } catch (reason) {
      setFailed(reason);
      setBusy(false);
    }
  }

  const gone = failed instanceof ApiError && failed.status === 404;
  return (
    <form onSubmit={accept} className="flex flex-col gap-6">
      {!found.knows && listed.length > 0 && (
        <Choice name={t.listed} value={who} onChange={setWho}>
          {listed.map((one) => (
            <option key={one.id} value={one.id}>
              {one.name}
            </option>
          ))}
          <option value={NEW}>{t.addNew}</option>
        </Choice>
      )}
      {!found.knows && who === NEW && (
        <Choice name={words.personForm.relation} value={relation} onChange={setRelation}>
          {RELATIONS.map((one) => (
            <option key={one} value={one}>
              {relationName(one, words)}
            </option>
          ))}
        </Choice>
      )}
      <Adult on={adult} onChange={setAdult} />
      {failed !== null && (
        <p role="alert" className="text-xl text-danger">
          {gone ? t.gone : explain(failed, words.didntSave, words)}
        </p>
      )}
      <button type="submit" disabled={busy || !adult} className={primary}>
        {busy ? words.oneMoment : t.agree}
      </button>
      <Link href="/" className={secondary}>
        {words.ring.notNowButton}
      </Link>
    </form>
  );
}

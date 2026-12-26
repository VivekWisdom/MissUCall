"use client";

import Link from "next/link";
import { useState } from "react";
import { CallLanguagePicker } from "@/components/call-language";
import { Chevron } from "@/components/chevron";
import { KeepSpace } from "@/components/keep-space";
import { LoadFailed } from "@/components/load-failed";
import { Loading } from "@/components/loading";
import { NotificationSettings } from "@/components/notifications";
import { OwnHoursSettings } from "@/components/own-hours";
import { PhoneLine } from "@/components/phone-line";
import { LanguageChoice, useWords } from "@/components/screens";
import { api, useLoad } from "@/lib/api";
import type { CallLanguage } from "@/lib/call-languages";
import type { Me, Person } from "@/lib/people";
import { heading, hint, quiet, secondary, title } from "@/lib/ui";

/** The language of the screens, and the language each person is called in. */
export function SettingsScreen() {
  const words = useWords();
  const t = words.settings;
  const { data: me, failed, reload } = useLoad<Me>("/api/me");
  const { data: people, failed: noPeople, reload: loadPeople } = useLoad<Person[]>("/api/people");

  if (!me || !people) {
    const error = failed ?? noPeople;
    const again = () => {
      reload();
      loadPeople();
    };
    return error ? <LoadFailed error={error} onRetry={again} /> : <Loading />;
  }
  return (
    <>
      <h1 className={title}>{words.nav.settings}</h1>
      <section className="flex flex-col gap-3">
        <LanguageChoice />
        <p className={hint}>{t.appHint}</p>
      </section>

      <Page href="/voice" name={words.voice.title} about={words.voice.about} />

      <section className="flex flex-col gap-5">
        <header className="flex flex-col gap-1">
          <h2 className={heading}>{t.calls}</h2>
          <p className={hint}>{t.callsHint}</p>
        </header>
        {people.map((person) => (
          <CallsWith key={person.id} person={person} offered={me.call_languages} />
        ))}
        {people.some((person) => !person.is_practice) && <p className={hint}>{t.theirName}</p>}
      </section>

      <OwnHoursSettings />

      {me.notify_key && <NotificationSettings publicKey={me.notify_key} />}

      <PhoneLine />

      <KeepSpace me={me} />

      {me.sees_numbers && (
        <Page href="/numbers" name={words.numbers.title} about={words.numbers.open} />
      )}

      <Link href="/setup" className={secondary}>
        {t.setupAgain}
      </Link>
      <p className="flex justify-center gap-8">
        <Link href="/how-it-works" className={`${quiet} flex items-center`}>
          {words.voice.howItWorks}
        </Link>
        <Link href="/privacy" className={`${quiet} flex items-center`}>
          {words.voice.privacy}
        </Link>
      </p>
    </>
  );
}

/** A page inside Settings. */
function Page({ href, name, about }: { href: string; name: string; about: string }) {
  return (
    <Link
      href={href}
      className="flex items-center gap-4 rounded-2xl border-2 border-foreground/20 px-5 py-4 focus-visible:outline-4 focus-visible:outline-offset-4 focus-visible:outline-foreground"
    >
      <span className="flex flex-1 flex-col gap-1">
        <span className={heading}>{name}</span>
        <span className={hint}>{about}</span>
      </span>
      <Chevron />
    </Link>
  );
}

function CallsWith({ person, offered }: { person: Person; offered: CallLanguage[] }) {
  const words = useWords();
  const [language, setLanguage] = useState(person.language);
  const [busy, setBusy] = useState(false);
  const [failed, setFailed] = useState(false);

  async function change(wanted: CallLanguage) {
    setLanguage(wanted);
    setBusy(true);
    setFailed(false);
    try {
      await api(`/api/people/${person.id}`, { method: "PATCH", json: { language: wanted } });
    } catch {
      setLanguage(language);
      setFailed(true);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="flex flex-col gap-2">
      <CallLanguagePicker
        title={words.settings.callsWith(person.name)}
        value={language}
        offered={offered}
        disabled={busy}
        onChange={change}
      />
      {failed && (
        <p role="alert" className="text-xl text-danger">
          {words.didntSave}
        </p>
      )}
    </div>
  );
}

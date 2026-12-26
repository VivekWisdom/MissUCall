"use client";

import Link from "next/link";
import { type FormEvent, useState } from "react";
import { Confirm } from "@/components/confirm";
import { LoadFailed } from "@/components/load-failed";
import { Loading } from "@/components/loading";
import { RecordStyle } from "@/components/record-style";
import { remember, useWords } from "@/components/screens";
import { VoiceConsent } from "@/components/voice-consent";
import { api, explain, loadSound, useLoad } from "@/lib/api";
import { htmlLang } from "@/lib/languages";
import { leavePhoneApp } from "@/components/phone-app";
import { stopHere } from "@/lib/notify";
import { type Me, openingFor, type Person, type Style } from "@/lib/people";
import { field, heading, hint, label, quiet, secondary, title } from "@/lib/ui";
import type { Words } from "@/lib/words";

/** Worked out while showing it, so that it follows a change of language. */
type Say = (t: Words) => string;

export function VoiceScreen() {
  const words = useWords();
  const t = words.voice;
  const { data: me, failed, reload } = useLoad<Me>("/api/me");
  const { data: people } = useLoad<Person[]>("/api/people");
  const [recording, setRecording] = useState<Style | null>(null);
  const [heard, setHeard] = useState<{ style: Style; url: string } | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<{ reason: unknown; otherwise: Say } | null>(null);

  if (!me) return failed ? <LoadFailed error={failed} onRetry={reload} /> : <Loading />;

  // Written for the same person that "Hear it" speaks to.
  const openings = me.styles.map((one) => ({ ...one, ...openingFor(one, me, people?.[0]) }));

  async function send(change: () => Promise<void>, otherwise: Say) {
    setBusy(true);
    setError(null);
    try {
      await change();
    } catch (reason) {
      setError({ reason, otherwise });
    } finally {
      setBusy(false);
    }
  }

  function rename(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const name = new FormData(event.currentTarget).get("name");
    void send(async () => {
      await api("/api/me", { method: "PATCH", json: { name } });
      setHeard(null);
      reload();
    }, (t) => t.yourNameDidntSave);
  }

  function hear(style: Style) {
    const person = people?.[0];
    if (!person) return;
    void send(async () => {
      const url = await loadSound(`/api/me/voices/${style}/opening?person_id=${person.id}`);
      if (heard) URL.revokeObjectURL(heard.url);
      setHeard({ style, url });
    }, (t) => t.openingFailed);
  }

  return (
    <>
      <header className="flex flex-col gap-2">
        <Link href="/settings" className={`${quiet} flex items-center self-start`}>
          {words.nav.settings}
        </Link>
        <h1 className={title}>{t.title}</h1>
        <p className="text-xl text-muted">{me.can_send_messages ? words.family.voiceAbout : t.about}</p>
        {me.is_visitor && <p className={hint}>{t.aboutCopy}</p>}
      </header>

      <form key={me.name} onSubmit={rename} className="flex flex-col gap-2">
        <label htmlFor="name" className={label}>
          {t.name}
        </label>
        <div className="flex gap-3">
          <input
            id="name"
            name="name"
            required
            maxLength={40}
            defaultValue={me.name}
            autoComplete="off"
            className={field}
          />
          <button type="submit" disabled={busy} className={`${secondary} w-auto! whitespace-nowrap`}>
            {words.save}
          </button>
        </div>
      </form>

      {error && (
        <p role="alert" className="text-xl text-danger">
          {explain(error.reason, error.otherwise(words), words)}
        </p>
      )}

      {!me.consented ? (
        <section className="flex flex-col gap-4">
          <h2 className={heading}>{t.consentFirst}</h2>
          <VoiceConsent onDone={reload} />
        </section>
      ) : (
        <section className="flex flex-col gap-2">
          <h2 className={heading}>{t.ways}</h2>
          <p className={hint}>{t.waysHint}</p>
          <ul className="flex flex-col divide-y divide-foreground/10">
            {openings.map(({ style, recorded, lang, text }) => (
              <li key={style} className="flex flex-col gap-3 py-6">
                <h3 className="text-2xl font-semibold">{words.styles[style]}</h3>
                <p lang={htmlLang(lang)} className="text-xl">
                  “{text}”
                </p>
                {heard?.style === style && (
                  <audio
                    controls
                    autoPlay
                    src={heard.url}
                    className="w-full"
                    aria-label={t.openingIn(words.styles[style].toLowerCase())}
                  />
                )}
                {recording === style ? (
                  <RecordStyle
                    style={style}
                    onCancel={() => setRecording(null)}
                    onDone={() => {
                      setRecording(null);
                      setHeard(null);
                      reload();
                    }}
                  />
                ) : recorded ? (
                  <>
                    <button
                      type="button"
                      disabled={busy}
                      onClick={() => hear(style)}
                      className={secondary}
                    >
                      {words.hearIt}
                    </button>
                    <div className="flex flex-wrap gap-x-6">
                      <button type="button" onClick={() => setRecording(style)} className={quiet}>
                        {t.recordAgain}
                      </button>
                      <Confirm
                        ask={t.remove}
                        warning={t.removeWarning}
                        confirm={t.remove}
                        busy={busy}
                        onConfirm={() =>
                          send(async () => {
                            await api(`/api/me/voices/${style}`, { method: "DELETE" });
                            setHeard(null);
                            reload();
                          }, (t) => t.voice.removeFailed)
                        }
                      />
                    </div>
                  </>
                ) : (
                  <button type="button" onClick={() => setRecording(style)} className={secondary}>
                    {t.recordOne(words.styles[style].toLowerCase())}
                  </button>
                )}
              </li>
            ))}
          </ul>
        </section>
      )}

      <Confirm
        ask={t.forgetMe}
        warning={t.forgetMeWarning}
        confirm={t.forgetMeConfirm}
        busy={busy}
        onConfirm={() =>
          send(async () => {
            await api("/api/me", { method: "DELETE" });
            await stopHere();
            leavePhoneApp();
            remember("en");
            window.location.reload(); // so that Back can't show pages kept from before
          }, (t) => t.voice.forgetMeFailed)
        }
      />
    </>
  );
}

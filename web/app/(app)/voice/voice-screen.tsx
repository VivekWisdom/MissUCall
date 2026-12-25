"use client";

import Link from "next/link";
import { type FormEvent, useState } from "react";
import { Confirm } from "@/components/confirm";
import { LoadFailed } from "@/components/load-failed";
import { RecordStyle } from "@/components/record-style";
import { VoiceConsent } from "@/components/voice-consent";
import { api, explain, loadSound, useLoad } from "@/lib/api";
import { type Me, openingFor, type Person, STYLE, type Style } from "@/lib/people";
import { field, heading, hint, label, quiet, secondary, title } from "@/lib/ui";

export function VoiceScreen() {
  const { data: me, failed, reload } = useLoad<Me>("/api/me");
  const { data: people } = useLoad<Person[]>("/api/people");
  const [recording, setRecording] = useState<Style | null>(null);
  const [heard, setHeard] = useState<{ style: Style; url: string } | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  if (!me) return failed ? <LoadFailed error={failed} onRetry={reload} /> : <p className={hint}>Loading…</p>;

  // Written for the same person that "Hear it" speaks to.
  const openings = me.styles.map((one) => ({ ...one, ...openingFor(one, me, people?.[0]) }));

  async function send(change: () => Promise<void>, otherwise: string) {
    setBusy(true);
    setError(null);
    try {
      await change();
    } catch (reason) {
      setError(explain(reason, otherwise));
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
    }, "That name didn’t save. Use a plain name without punctuation.");
  }

  function hear(style: Style) {
    const person = people?.[0];
    if (!person) return;
    void send(async () => {
      const url = await loadSound(`/api/me/voices/${style}/opening?person_id=${person.id}`);
      if (heard) URL.revokeObjectURL(heard.url);
      setHeard({ style, url });
    }, "The opening couldn’t be made just now. Try again in a moment.");
  }

  return (
    <>
      <header className="flex flex-col gap-2">
        <h1 className={title}>My voice</h1>
        <p className="text-xl text-muted">
          The app opens each call in a copy of your voice, and says it’s an AI. The copy says
          nothing else.
        </p>
        {me.is_visitor && (
          <p className={hint}>
            Your voice is copied by Sarvam. The copy is deleted with your space after three days, or
            sooner if you delete it here.
          </p>
        )}
      </header>

      <form key={me.name} onSubmit={rename} className="flex flex-col gap-2">
        <label htmlFor="name" className={label}>
          Your name, as they know it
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
          <button type="submit" disabled={busy} className={`${secondary} w-auto!`}>
            Save
          </button>
        </div>
      </form>

      {error && (
        <p role="alert" className="text-xl text-danger">
          {error}
        </p>
      )}

      {!me.consented ? (
        <section className="flex flex-col gap-4">
          <h2 className={heading}>First, your consent</h2>
          <VoiceConsent onDone={reload} />
        </section>
      ) : (
        <section className="flex flex-col gap-2">
          <h2 className={heading}>Ways to open a call</h2>
          <p className={hint}>
            Record the ones you want. You choose one for each person, or just before a call.
          </p>
          <ul className="flex flex-col divide-y divide-foreground/10">
            {openings.map(({ style, recorded, lang, text }) => (
              <li key={style} className="flex flex-col gap-3 py-6">
                <h3 className="text-2xl font-semibold">{STYLE[style]}</h3>
                <p lang={lang} className="text-xl">
                  “{text}”
                </p>
                {heard?.style === style && (
                  <audio
                    controls
                    autoPlay
                    src={heard.url}
                    className="w-full"
                    aria-label={`The ${STYLE[style].toLowerCase()} opening in your voice`}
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
                      Hear it
                    </button>
                    <div className="flex flex-wrap gap-x-6">
                      <button type="button" onClick={() => setRecording(style)} className={quiet}>
                        Record it again
                      </button>
                      <Confirm
                        ask="Delete this voice"
                        warning="This deletes the voice here and at Sarvam. It can’t be undone."
                        confirm="Delete this voice"
                        busy={busy}
                        onConfirm={() =>
                          send(async () => {
                            await api(`/api/me/voices/${style}`, { method: "DELETE" });
                            setHeard(null);
                            reload();
                          }, "That voice couldn’t be deleted. Try again in a moment.")
                        }
                      />
                    </div>
                  </>
                ) : (
                  <button type="button" onClick={() => setRecording(style)} className={secondary}>
                    Record {STYLE[style].toLowerCase()}
                  </button>
                )}
              </li>
            ))}
          </ul>
        </section>
      )}

      <Confirm
        ask="Delete everything about me"
        warning="This deletes your voices here and at Sarvam, and everyone you added with all their calls and memories. It can’t be undone."
        confirm="Delete everything"
        busy={busy}
        onConfirm={() =>
          send(async () => {
            await api("/api/me", { method: "DELETE" });
            setHeard(null);
            reload();
          }, "Not everything could be deleted. Try again in a moment.")
        }
      />
      <p className="flex justify-center gap-8">
        <Link href="/how-it-works" className={`${quiet} flex items-center`}>
          How it works
        </Link>
        <Link href="/privacy" className={`${quiet} flex items-center`}>
          Privacy
        </Link>
      </p>
    </>
  );
}

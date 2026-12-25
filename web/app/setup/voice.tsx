"use client";

import { useState } from "react";
import { RecordStyle } from "@/components/record-style";
import { useWords } from "@/components/screens";
import { VoiceConsent } from "@/components/voice-consent";
import { explain, loadSound, useLoad } from "@/lib/api";
import type { Person } from "@/lib/people";
import { hint, primary, secondary, title } from "@/lib/ui";
import type { StepProps } from "./setup-screen";

export function Voice({ me, reload, next }: StepProps) {
  const words = useWords();
  const t = words.setupVoice;
  const { data: people } = useLoad<Person[]>("/api/people");
  const [sound, setSound] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const recorded = me.styles.find((one) => one.recorded)?.style;

  async function hear() {
    if (!people?.[0]) return;
    setBusy(true);
    setError(null);
    try {
      setSound(await loadSound(`/api/me/voices/${recorded}/opening?person_id=${people[0].id}`));
    } catch (reason) {
      setError(explain(reason, words.openingFailed, words));
    } finally {
      setBusy(false);
    }
  }

  if (recorded) {
    return (
      <>
        <div className="flex flex-1 flex-col gap-6">
          <h1 className={title}>{t.ready}</h1>
          <p className="text-xl">{t.readyText}</p>
          {sound && (
            <audio controls autoPlay src={sound} className="w-full" aria-label={t.player} />
          )}
          <button type="button" onClick={hear} disabled={busy} className={secondary}>
            {busy ? words.oneMoment : words.hearIt}
          </button>
          {error && (
            <p role="alert" className="text-xl text-danger">
              {error}
            </p>
          )}
        </div>
        <button type="button" onClick={next} className={primary}>
          {words.next}
        </button>
      </>
    );
  }
  return (
    <div className="flex flex-1 flex-col gap-6">
      <h1 className={title}>{t.title}</h1>
      {me.consented ? (
        <>
          <p className="text-xl">{t.thanks}</p>
          <RecordStyle style="warm" onDone={reload} />
        </>
      ) : (
        <>
          <p className="text-xl">{t.text}</p>
          <VoiceConsent onDone={reload} />
          <p className={hint}>{me.is_visitor ? t.visitorCopy : t.ownerCopy}</p>
        </>
      )}
    </div>
  );
}

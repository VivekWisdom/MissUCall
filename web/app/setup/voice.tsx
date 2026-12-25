"use client";

import { useState } from "react";
import { RecordStyle } from "@/components/record-style";
import { VoiceConsent } from "@/components/voice-consent";
import { explain, loadSound, useLoad } from "@/lib/api";
import type { Person } from "@/lib/people";
import { hint, primary, secondary, title } from "@/lib/ui";
import type { StepProps } from "./setup-screen";

export function Voice({ me, reload, next }: StepProps) {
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
      setError(explain(reason, "The opening couldn’t be made just now. Try again in a moment."));
    } finally {
      setBusy(false);
    }
  }

  if (recorded) {
    return (
      <>
        <div className="flex flex-1 flex-col gap-6">
          <h1 className={title}>Your voice is ready</h1>
          <p className="text-xl">
            Calls now open in it, and it says nothing else. You can add happier or quieter versions
            in My voice, or delete it there.
          </p>
          {sound && (
            <audio controls autoPlay src={sound} className="w-full" aria-label="The opening in your voice" />
          )}
          <button type="button" onClick={hear} disabled={busy} className={secondary}>
            {busy ? "One moment…" : "Hear it"}
          </button>
          {error && (
            <p role="alert" className="text-xl text-danger">
              {error}
            </p>
          )}
        </div>
        <button type="button" onClick={next} className={primary}>
          Next
        </button>
      </>
    );
  }
  return (
    <div className="flex flex-1 flex-col gap-6">
      <h1 className={title}>Open calls in your own voice</h1>
      {me.consented ? (
        <>
          <p className="text-xl">Thank you. Now one recording, for a warm opening.</p>
          <RecordStyle style="warm" onDone={reload} />
        </>
      ) : (
        <>
          <p className="text-xl">
            Record about 14 seconds, and the app can open calls in a copy of your voice. If you skip
            this, calls open in an AI voice.
          </p>
          <VoiceConsent onDone={reload} />
          <p className={hint}>
            Sarvam makes and keeps the copy.{" "}
            {me.is_visitor
              ? "It’s deleted with your space after three days, or when you delete it."
              : "Delete it any time in My voice."}
          </p>
        </>
      )}
    </div>
  );
}

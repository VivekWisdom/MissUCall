"use client";

import { useState } from "react";
import { api } from "@/lib/api";
import { hint } from "@/lib/ui";
import { Record } from "./record";
import { useWords } from "./screens";

/** Said aloud, so each keeps its own language whatever the screen is in. */
const CONSENT = {
  hi: "यह मेरी अपनी आवाज़ है, और इसे इस ऐप में क्लोन करने की मेरी अनुमति है।",
  bn: "এটা আমার নিজের গলা, আর এই অ্যাপে এটা ক্লোন করার অনুমতি আমি দিচ্ছি।",
  en: "This is my own voice, and I agree to clone it for this app.",
};

/** The ticked box, then the spoken sentence. Nothing is cloned without both. */
export function VoiceConsent({ onDone }: { onDone: () => void }) {
  const t = useWords().voiceConsent;
  const [agreed, setAgreed] = useState(false);
  return (
    <>
      <label className="flex items-start gap-4 text-xl">
        <input
          type="checkbox"
          checked={agreed}
          onChange={(event) => setAgreed(event.target.checked)}
          className="mt-1 size-6 shrink-0 accent-accent"
        />
        {t.agree}
      </label>
      {agreed && (
        <>
          <p className="text-xl">{t.sayOne}</p>
          {Object.entries(CONSENT).map(([language, sentence]) => (
            <p
              key={language}
              lang={language}
              className="border-l-4 border-accent pl-4 text-2xl font-semibold"
            >
              {sentence}
            </p>
          ))}
          <Record
            seconds={10}
            start={t.record}
            save={t.save}
            saving={t.listening}
            onSave={async (clip) => {
              await api("/api/me/voice-consent?agreed=true", { method: "POST", body: clip });
              setAgreed(false);
              onDone();
            }}
          />
          <p className={hint}>{t.keepTime}</p>
        </>
      )}
    </>
  );
}

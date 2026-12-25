"use client";

import { useState } from "react";
import { api } from "@/lib/api";
import { hint } from "@/lib/ui";
import { Record } from "./record";

const CONSENT = {
  hi: "यह मेरी अपनी आवाज़ है, और इसे इस ऐप में क्लोन करने की मेरी अनुमति है।",
  bn: "এটা আমার নিজের গলা, আর এই অ্যাপে এটা ক্লোন করার অনুমতি আমি দিচ্ছি।",
  en: "This is my own voice, and I agree to clone it for this app.",
};

/** The ticked box, then the spoken sentence. Nothing is cloned without both. */
export function VoiceConsent({ onDone }: { onDone: () => void }) {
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
        This is my own voice, and I agree to clone it. I won’t clone anyone else’s.
      </label>
      {agreed && (
        <>
          <p className="text-xl">Now say one of these aloud:</p>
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
            start="Record the sentence"
            save="Save my consent"
            saving="Listening…"
            onSave={async (clip) => {
              await api("/api/me/voice-consent?agreed=true", { method: "POST", body: clip });
              setAgreed(false);
              onDone();
            }}
          />
          <p className={hint}>We keep the time you agreed, not this recording.</p>
        </>
      )}
    </>
  );
}

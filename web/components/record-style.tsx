"use client";

import { api } from "@/lib/api";
import type { Style } from "@/lib/people";
import { hint } from "@/lib/ui";
import { Record } from "./record";

/** The clone copies the mood of the recording, so say how to sound. */
const HOW: { [style in Style]: string } = {
  warm: "Talk softly and kindly, as if you’re asking someone you love about their day.",
  neutral: "Talk in your everyday voice, as if you’re telling someone your plans for the week.",
  happy: "Smile while you talk, as if you’re sharing good news.",
  expressive: "Tell a funny story with lots of feeling, the way you would at a family dinner.",
  sad: "Talk slowly and gently, as if you’re telling someone how much you miss them.",
};

type Props = { style: Style; onDone: () => void; onCancel?: () => void };

export function RecordStyle({ style, onDone, onCancel }: Props) {
  return (
    <>
      <p className="text-xl font-semibold">{HOW[style]}</p>
      <p className={hint}>
        Say anything you like, in any language. Keep the same feeling throughout, in a quiet room.
      </p>
      <Record
        seconds={14}
        start="Start recording"
        save="Make my voice"
        saving="Making your voice…"
        onCancel={onCancel}
        onSave={async (clip) => {
          await api(`/api/me/voices/${style}`, { method: "PUT", body: clip });
          onDone();
        }}
      />
    </>
  );
}

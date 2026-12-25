"use client";

import { api } from "@/lib/api";
import type { Style } from "@/lib/people";
import { hint } from "@/lib/ui";
import { Record } from "./record";
import { useWords } from "./screens";

type Props = { style: Style; onDone: () => void; onCancel?: () => void };

/** The clone copies the mood of the recording, so this says how to sound. */
export function RecordStyle({ style, onDone, onCancel }: Props) {
  const t = useWords().recordStyle;
  return (
    <>
      <p className="text-xl font-semibold">{t[style]}</p>
      <p className={hint}>{t.anything}</p>
      <Record
        seconds={14}
        start={t.start}
        save={t.save}
        saving={t.saving}
        onCancel={onCancel}
        onSave={async (clip) => {
          await api(`/api/me/voices/${style}`, { method: "PUT", body: clip });
          onDone();
        }}
      />
    </>
  );
}

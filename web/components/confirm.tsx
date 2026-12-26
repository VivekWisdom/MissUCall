"use client";

import { useState } from "react";
import { danger, quiet, secondary } from "@/lib/ui";
import { useWords } from "./screens";

type Props = {
  /** The link that opens the question. */
  ask: string;
  warning: string;
  confirm: string;
  onConfirm: () => Promise<void>;
  busy?: boolean;
  /** Shows from the start that this is serious. */
  red?: boolean;
};

/** A second step before anything that can't be undone. */
export function Confirm({ ask, warning, confirm, onConfirm, busy, red }: Props) {
  const t = useWords();
  const [open, setOpen] = useState(false);
  if (!open) {
    return (
      <button type="button" onClick={() => setOpen(true)} disabled={busy} className={red ? danger : quiet}>
        {ask}
      </button>
    );
  }
  return (
    <div className="flex flex-col gap-3">
      <p className="text-lg">{warning}</p>
      <button
        type="button"
        disabled={busy}
        className={red ? danger : `${secondary} text-danger`}
        onClick={async () => {
          await onConfirm();
          setOpen(false);
        }}
      >
        {confirm}
      </button>
      <button type="button" onClick={() => setOpen(false)} disabled={busy} className={quiet}>
        {t.keepIt}
      </button>
    </div>
  );
}

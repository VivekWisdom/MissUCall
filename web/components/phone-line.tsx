"use client";

import { useState } from "react";
import { api, useLoad } from "@/lib/api";
import { heading, hint } from "@/lib/ui";
import { useWords } from "./screens";

type Line = {
  shared: boolean;
  on: boolean;
  number: string | null;
  calls_a_day: number;
  has_own: boolean;
  only_my_people: boolean;
  turned_away: number;
};

/** The user's switches for the number that the AI answers. Both are off until pressed. */
export function PhoneLine() {
  const words = useWords();
  const t = words.jumboLine;
  const { data: line, reload } = useLoad<Line>("/api/me/line");
  const [busy, setBusy] = useState(false);
  const [failed, setFailed] = useState(false);
  if (!line || !(line.shared || line.has_own)) return null;

  async function change(values: { on: boolean } | { only_my_people: boolean }) {
    setBusy(true);
    setFailed(false);
    try {
      await api("/api/me/line", { method: "PATCH", json: values });
      reload();
    } catch {
      setFailed(true);
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="flex flex-col gap-4">
      <h2 className={heading}>{t.title}</h2>
      <label className="flex items-start gap-4 text-xl">
        <input
          type="checkbox"
          checked={line.shared ? line.on : line.only_my_people}
          disabled={busy}
          onChange={(event) =>
            change(
              line.shared ? { on: event.target.checked } : { only_my_people: event.target.checked },
            )
          }
          className="mt-1 size-6 shrink-0 accent-accent"
        />
        <span className="min-w-0">
          {line.shared ? t.share : t.only}
          <span className={`block ${hint}`}>{line.shared ? t.shareHint : t.onlyHint}</span>
        </span>
      </label>
      {line.shared && line.on && (
        <p className="text-xl">
          {line.number && <span className="block font-semibold">{t.number(line.number)}</span>}
          {t.limit(line.calls_a_day)}
        </p>
      )}
      {line.has_own && line.only_my_people && <p className="text-xl">{t.away(line.turned_away)}</p>}
      {failed && (
        <p role="alert" className="text-xl text-danger">
          {words.didntSave}
        </p>
      )}
    </section>
  );
}

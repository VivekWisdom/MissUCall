"use client";

import { useState } from "react";
import { api, useLoad } from "@/lib/api";
import { dayNames, ownZone } from "@/lib/times";
import { field, heading, hint, primary, secondary } from "@/lib/ui";
import { LoadFailed } from "./load-failed";
import { Loading } from "./loading";
import { useWords } from "./screens";

const DAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"] as const;
type Span = { from: string; to: string };
type Hours = Record<(typeof DAYS)[number], Span | null>;
type View = { hours: Hours | null; timezone: string | null; help_in_quiet: boolean };

/** Only what the form starts with. What counts is what they save. */
const SUGGESTED: Span = { from: "09:00", to: "20:00" };
const NOT_CHOSEN = Object.fromEntries(DAYS.map((day) => [day, SUGGESTED])) as Hours;

/** When the user's own phone may ring. Nobody else ever sees these hours. */
export function OwnHours({ save: saveText, onSaved }: { save?: string; onSaved?: () => void }) {
  const { data, failed, reload } = useLoad<View>("/api/me/hours");
  if (!data) return failed ? <LoadFailed error={failed} onRetry={reload} /> : <Loading />;
  return <Form start={data} saveText={saveText} onSaved={onSaved} />;
}

function Form({
  start,
  saveText,
  onSaved,
}: {
  start: View;
  saveText?: string;
  onSaved?: () => void;
}) {
  const words = useWords();
  const t = words.account;
  const [hours, setHours] = useState(start.hours ?? NOT_CHOSEN);
  const [state, setState] = useState<"" | "busy" | "saved" | "failed">("");
  const names = dayNames(words);

  function change(day: (typeof DAYS)[number], span: Span | null) {
    setState("");
    setHours({ ...hours, [day]: span });
  }

  async function save() {
    setState("busy");
    try {
      await api("/api/me/hours", { method: "PUT", json: { hours, timezone: ownZone() } });
      setState("saved");
      onSaved?.();
    } catch {
      setState("failed");
    }
  }

  return (
    <div className="flex flex-col gap-5">
      <form
        className="flex flex-col gap-4"
        onSubmit={(event) => {
          event.preventDefault();
          void save();
        }}
      >
        {DAYS.map((day, at) => (
          <Day key={day} name={names[at]} span={hours[day]} onChange={(span) => change(day, span)} />
        ))}
        <button
          type="button"
          className={secondary}
          onClick={() => {
            setState("");
            setHours(Object.fromEntries(DAYS.map((day) => [day, hours.mon])) as Hours);
          }}
        >
          {t.sameAll}
        </button>
        <button type="submit" disabled={state === "busy"} className={primary}>
          {saveText ?? words.save}
        </button>
        <p role="status" className="text-lg font-semibold empty:hidden">
          {state === "saved" && t.saved}
        </p>
        {state === "failed" && (
          <p role="alert" className="text-xl text-danger">
            {words.didntSave}
          </p>
        )}
      </form>
      <Help start={start.help_in_quiet} />
    </div>
  );
}

function Day({
  name,
  span,
  onChange,
}: {
  name: string;
  span: Span | null;
  onChange: (span: Span | null) => void;
}) {
  const words = useWords();
  const t = words.account;
  // Kept while the day is off, so that switching it on again brings the same times back.
  const [last, setLast] = useState(span ?? SUGGESTED);
  const set = (to: Span) => {
    setLast(to);
    onChange(to);
  };
  return (
    <fieldset className="flex min-w-0 flex-col gap-2 border-b-2 border-foreground/10 pb-4">
      <legend className="sr-only">{name}</legend>
      <label className="flex min-h-12 cursor-pointer items-center gap-3 text-xl font-semibold">
        <input
          type="checkbox"
          checked={span !== null}
          onChange={(event) => onChange(event.target.checked ? last : null)}
          className="size-7 shrink-0 accent-accent"
        />
        <span className="flex-1">{name}</span>
        {!span && <span className="text-lg font-normal text-muted">{t.noCalls}</span>}
      </label>
      {span && (
        <div className="flex gap-2">
          {(["from", "to"] as const).map((end) => (
            <label key={end} className="flex min-w-0 flex-1 flex-col gap-1">
              <span className="text-lg">{words.timesEditor[end]}</span>
              <input
                type="time"
                required
                value={span[end]}
                onChange={(event) => set({ ...span, [end]: event.target.value })}
                className={`${field} min-w-0 px-2! text-lg!`}
              />
            </label>
          ))}
        </div>
      )}
      {span && span.from && span.to && span.to <= span.from && <p className={hint}>{t.nextDay}</p>}
    </fieldset>
  );
}

/** On unless they switch it off: someone may need them at night. */
function Help({ start }: { start: boolean }) {
  const words = useWords();
  const t = words.account;
  const [on, setOn] = useState(start);
  const [failed, setFailed] = useState(false);

  async function change(wanted: boolean) {
    setOn(wanted);
    setFailed(false);
    try {
      await api("/api/me/hours/help", { method: "PUT", json: { on: wanted } });
    } catch {
      setOn(!wanted);
      setFailed(true);
    }
  }

  return (
    <div className="flex flex-col gap-2">
      <label className="flex cursor-pointer items-start gap-3 text-xl font-semibold">
        <input
          type="checkbox"
          checked={on}
          onChange={(event) => void change(event.target.checked)}
          className="mt-0.5 size-7 shrink-0 accent-accent"
        />
        {t.helpRings}
      </label>
      <p className={hint}>{t.helpHint}</p>
      {failed && (
        <p role="alert" className="text-xl text-danger">
          {words.didntSave}
        </p>
      )}
    </div>
  );
}

/** For Settings: closed, because seven days would push everything else off the screen. */
export function OwnHoursSettings() {
  const t = useWords().account;
  const [open, setOpen] = useState(false);
  return (
    <details
      className="rounded-2xl border-2 border-foreground/20 px-3 py-4"
      onToggle={(event) => setOpen(event.currentTarget.open)}
    >
      <summary className={`${heading} cursor-pointer`}>{t.hours}</summary>
      <div className="flex flex-col gap-5 pt-4">
        <p className={hint}>{t.hoursAbout}</p>
        {open && <OwnHours />}
      </div>
    </details>
  );
}

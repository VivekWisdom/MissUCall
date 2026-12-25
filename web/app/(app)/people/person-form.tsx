"use client";

import { type FormEvent, useId, useState } from "react";
import { useLoad } from "@/lib/api";
import { type Me, type Person, STYLE, type Style } from "@/lib/people";
import { field, hint, label, primary } from "@/lib/ui";

const RELATIONS = [
  "mother",
  "father",
  "grandparent",
  "aunt",
  "uncle",
  "sister",
  "brother",
  "cousin",
  "friend",
];
const EVERY: [number, string][] = [
  [1, "Every day"],
  [3, "Every three days"],
  [7, "Every week"],
  [14, "Every two weeks"],
  [30, "Every month"],
];

type Props = {
  person?: Person;
  busy: boolean;
  submit: string;
  onSubmit: (values: Record<string, unknown>) => void;
};

function Row({
  name,
  note,
  children,
}: {
  name: string;
  note?: string;
  children: React.ReactNode;
}) {
  return (
    <label className="flex flex-col gap-2">
      <span className={label}>{name}</span>
      {children}
      {note && <span className={hint}>{note}</span>}
    </label>
  );
}

export function PersonForm({ person, busy, submit, onSubmit }: Props) {
  const relations = useId();
  const { data: me } = useLoad<Me>("/api/me");
  const [style, setStyle] = useState<Style>(person?.opening_style ?? "warm");
  const [adult, setAdult] = useState(person ? String(person.is_adult) : "");
  const every = person?.every_days ?? 7;
  const choices = EVERY.some(([count]) => count === every)
    ? EVERY
    : [...EVERY, [every, `Every ${every} days`] as [number, string]];
  const zones = [...new Set(["Asia/Kolkata", ...Intl.supportedValuesOf("timeZone")])];
  const chosen = me?.styles.find((one) => one.style === style);

  function send(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const values: Record<string, unknown> = {
      name: form.get("name"),
      relation: form.get("relation"),
      is_adult: adult === "true",
      every_days: Number(form.get("every_days")),
      good_time: form.get("good_time"),
      timezone: form.get("timezone"),
      opening_style: style,
    };
    if (form.get("last_talked_on")) values.last_talked_on = form.get("last_talked_on");
    if (adult === "true" && !person?.mood_refused) {
      values.mood_enabled = form.get("mood_enabled") === "on";
    }
    onSubmit(values);
  }

  return (
    <form onSubmit={send} className="flex flex-col gap-6">
      <Row name="What do you call them?" note="The AI says this too. Hindi script sounds best, like मौसी.">
        <input
          name="name"
          required
          maxLength={40}
          defaultValue={person?.name}
          autoComplete="off"
          className={field}
        />
      </Row>
      <Row name="They are your…">
        <input
          name="relation"
          required
          maxLength={40}
          list={relations}
          defaultValue={person?.relation}
          autoComplete="off"
          className={field}
        />
        <datalist id={relations}>
          {RELATIONS.map((relation) => (
            <option key={relation} value={relation} />
          ))}
        </datalist>
      </Row>
      <Row name="Their age">
        <select
          required
          value={adult}
          onChange={(event) => setAdult(event.target.value)}
          className={field}
        >
          <option value="" disabled>
            Choose
          </option>
          <option value="true">18 or over</option>
          <option value="false">Under 18</option>
        </select>
      </Row>
      <Row
        name="When did you last talk?"
        note={person ? "Leave this empty to keep what’s there." : "Leave this empty if you don’t remember."}
      >
        <input name="last_talked_on" type="date" className={field} />
      </Row>
      <Row name="How often do you want to talk?">
        <select name="every_days" defaultValue={every} className={field}>
          {choices.map(([count, text]) => (
            <option key={count} value={count}>
              {text}
            </option>
          ))}
        </select>
      </Row>
      <Row name="What time suits them?">
        <select name="good_time" defaultValue={person?.good_time ?? "any"} className={field}>
          <option value="any">Any time</option>
          <option value="morning">Morning</option>
          <option value="afternoon">Afternoon</option>
          <option value="evening">Evening</option>
        </select>
      </Row>
      <Row name="Their time zone">
        <select
          name="timezone"
          defaultValue={person?.timezone ?? "Asia/Kolkata"}
          className={field}
        >
          {zones.map((zone) => (
            <option key={zone} value={zone}>
              {zone.replaceAll("_", " ")}
            </option>
          ))}
        </select>
      </Row>
      <Row
        name="How the call opens"
        note={
          chosen && !chosen.recorded
            ? "You haven’t recorded this one, so another of your voices is used. Record it in My voice."
            : undefined
        }
      >
        <select
          value={style}
          onChange={(event) => setStyle(event.target.value as Style)}
          className={field}
        >
          {(Object.keys(STYLE) as Style[]).map((one) => (
            <option key={one} value={one}>
              {STYLE[one]}
            </option>
          ))}
        </select>
      </Row>
      {adult === "true" &&
        (person?.mood_refused ? (
          <p className={hint}>They asked us not to note their mood, so we don’t.</p>
        ) : (
          <label className="flex items-start gap-4 text-xl">
            <input
              name="mood_enabled"
              type="checkbox"
              defaultChecked={person?.mood_enabled ?? true}
              className="mt-1 size-6 shrink-0 accent-accent"
            />
            <span>
              Note their mood after a chat with Meera
              <span className={`block ${hint}`}>She tells them first, and they can say no.</span>
            </span>
          </label>
        ))}
      <button type="submit" disabled={busy} className={primary}>
        {submit}
      </button>
    </form>
  );
}

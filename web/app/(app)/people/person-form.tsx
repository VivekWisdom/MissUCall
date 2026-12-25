"use client";

import { type FormEvent, useState, useSyncExternalStore } from "react";
import { CallLanguagePicker } from "@/components/call-language";
import { TimesEditor } from "@/components/times-editor";
import { useLoad } from "@/lib/api";
import { CALL_LANGUAGE, type CallLanguage } from "@/lib/call-languages";
import { capitalise, type Me, type Person, RELATIONS, STYLE, type Style } from "@/lib/people";
import {
  clockIn,
  INDIA,
  NO_TIMES,
  ownZone,
  problemWith,
  sameClock,
  type Times,
  zoneName,
} from "@/lib/times";
import { field, hint, label, primary } from "@/lib/ui";

const OTHER = "other";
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
  /** Only what a first call needs. The rest keeps its usual value. */
  short?: boolean;
  onSubmit: (values: Record<string, unknown>) => void;
};

const never = () => () => {};

function zoneText(zone: string, mine: string | null) {
  const place = zone === INDIA ? "India" : "Where you are";
  const both = zone === INDIA && zone === mine ? ", same as you" : "";
  return `${place}${both} (${zone.replaceAll("_", " ")})`;
}

function Row({
  name,
  note,
  children,
}: {
  name: string;
  note?: React.ReactNode;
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

export function PersonForm({ person, busy, submit, short, onSubmit }: Props) {
  const saved = person?.relation.toLowerCase() ?? "";
  const known = !person || RELATIONS.includes(saved);
  const [relation, setRelation] = useState(known ? saved : OTHER);
  const { data: me } = useLoad<Me>("/api/me");
  const [language, setLanguage] = useState<CallLanguage>(person?.language ?? "hi");
  const [style, setStyle] = useState<Style>(person?.opening_style ?? "warm");
  const [adult, setAdult] = useState(person ? String(person.is_adult) : "");
  const every = person?.every_days ?? 7;
  const choices = EVERY.some(([count]) => count === every)
    ? EVERY
    : [...EVERY, [every, `Every ${every} days`] as [number, string]];
  // Known only in the browser, so the page made beforehand leaves it out.
  const mine = useSyncExternalStore(never, ownZone, () => null);
  const [zone, setZone] = useState(person?.timezone ?? "");
  const likely = [...new Set([mine, INDIA].filter((one) => one !== null))];
  const zones = [
    ...new Set([...Intl.supportedValuesOf("timeZone").map(zoneName), ...(zone ? [zone] : [])]),
  ].sort();
  const [times, setTimes] = useState<Times>(NO_TIMES);
  const [problem, setProblem] = useState<string | null>(null);
  // Once they're added, their page has a place for these.
  const asksTimes = !short && !person;
  const chosen = me?.styles.find((one) => one.style === style);

  function send(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const values: Record<string, unknown> = {
      name: form.get("name"),
      relation: relation === OTHER ? form.get("relation") : relation,
      language,
      is_adult: adult === "true",
      timezone: zone,
    };
    if (!short) {
      values.every_days = Number(form.get("every_days"));
      values.opening_style = style;
    }
    if (asksTimes) {
      const found = problemWith(times);
      setProblem(found);
      if (found) return;
      values.availability = times;
    }
    if (form.get("last_talked_on")) values.last_talked_on = form.get("last_talked_on");
    if (adult === "true" && !person?.mood_refused) {
      values.mood_enabled = form.get("mood_enabled") === "on";
    }
    onSubmit(values);
  }

  return (
    <form onSubmit={send} className="flex flex-col gap-6">
      <Row
        name="What do you call them?"
        note={
          <>
            The AI says this too. {CALL_LANGUAGE[language].typing}, like{" "}
            <span lang={language}>{CALL_LANGUAGE[language].them}</span>.
          </>
        }
      >
        <input
          name="name"
          required
          maxLength={40}
          defaultValue={person?.name}
          autoComplete="off"
          className={field}
        />
      </Row>
      <CallLanguagePicker
        title="Language of their calls"
        value={language}
        offered={me?.call_languages ?? [language]}
        onChange={setLanguage}
      />
      <Row name="They are your…">
        <select
          required
          value={relation}
          onChange={(event) => setRelation(event.target.value)}
          className={field}
        >
          <option value="" disabled>
            Choose
          </option>
          {RELATIONS.map((one) => (
            <option key={one} value={one}>
              {capitalise(one)}
            </option>
          ))}
          <option value={OTHER}>Someone else</option>
        </select>
      </Row>
      {relation === OTHER && (
        <Row name="Who are they to you?" note="For example, neighbour or teacher.">
          <input
            name="relation"
            required
            maxLength={40}
            defaultValue={known ? "" : person?.relation}
            autoComplete="off"
            className={field}
          />
        </Row>
      )}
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
      {!short && (
        <>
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
        </>
      )}
      <Row
        name="Their time zone"
        note={zone && mine && !sameClock(zone) ? `It’s ${clockIn(zone)} there now.` : undefined}
      >
        <select
          required
          value={zone}
          onChange={(event) => setZone(event.target.value)}
          className={field}
        >
          <option value="" disabled>
            Choose where they live
          </option>
          <optgroup label="Likely">
            {likely.map((one) => (
              <option key={one} value={one}>
                {zoneText(one, mine)}
              </option>
            ))}
          </optgroup>
          <optgroup label="All">
            {zones
              .filter((one) => !likely.includes(one))
              .map((one) => (
                <option key={one} value={one}>
                  {one.replaceAll("_", " ")}
                </option>
              ))}
          </optgroup>
        </select>
      </Row>
      {short && (
        <p className={hint}>You can add the times that suit them later, on their page.</p>
      )}
      {asksTimes && (
        <fieldset className="flex min-w-0 flex-col gap-4">
          <legend className={`${label} mb-2`}>When suits them?</legend>
          <TimesEditor
            value={times}
            onChange={(changed) => {
              setTimes(changed);
              setProblem(null);
            }}
            zone={zone}
          />
          <p className={hint}>Not sure yet? Leave this empty and add their times later.</p>
        </fieldset>
      )}
      {!short && (
        <>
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
        </>
      )}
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
      {problem && (
        <p role="alert" className="text-xl text-danger">
          {problem}
        </p>
      )}
      <button type="submit" disabled={busy} className={primary}>
        {submit}
      </button>
    </form>
  );
}

"use client";

import { type FormEvent, useState, useSyncExternalStore } from "react";
import { CallLanguagePicker } from "@/components/call-language";
import { Marked } from "@/components/marked";
import { useWords } from "@/components/screens";
import { TimesEditor } from "@/components/times-editor";
import { useLoad } from "@/lib/api";
import { CALL_LANGUAGE, type CallLanguage } from "@/lib/call-languages";
import { type Me, type Person, RELATIONS, relationName, type Style } from "@/lib/people";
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
import type { Words } from "@/lib/words";

const OTHER = "other";
const EVERY = [1, 3, 7, 14, 30]; // days

type Props = {
  person?: Person;
  busy: boolean;
  submit: string;
  /** Only what a first call needs. The rest keeps its usual value. */
  short?: boolean;
  onSubmit: (values: Record<string, unknown>) => void;
};

const never = () => () => {};

function zoneText(zone: string, mine: string | null, t: Words["personForm"]) {
  const name = zone.replaceAll("_", " ");
  if (zone !== INDIA) return t.whereYouAre(name);
  return zone === mine ? t.indiaLikeYou(name) : t.india(name);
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
  const words = useWords();
  const t = words.personForm;
  const saved = person?.relation.toLowerCase() ?? "";
  const known = !person || RELATIONS.includes(saved);
  const [relation, setRelation] = useState(known ? saved : OTHER);
  const { data: me } = useLoad<Me>("/api/me");
  const [language, setLanguage] = useState<CallLanguage>(person?.language ?? "hi");
  const [style, setStyle] = useState<Style>(person?.opening_style ?? "warm");
  const [adult, setAdult] = useState(person ? String(person.is_adult) : "");
  const every = person?.every_days ?? 7;
  const choices = [...new Set([...EVERY, every])];
  // Known only in the browser, so the page made beforehand leaves it out.
  const mine = useSyncExternalStore(never, ownZone, () => null);
  const [zone, setZone] = useState(person?.timezone ?? "");
  const likely = [...new Set([mine, INDIA].filter((one) => one !== null))];
  const zones = [
    ...new Set([...Intl.supportedValuesOf("timeZone").map(zoneName), ...(zone ? [zone] : [])]),
  ].sort();
  const [times, setTimes] = useState<Times>(NO_TIMES);
  const [checked, setChecked] = useState(false);
  const problem = checked && problemWith(times, words);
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
      setChecked(true);
      if (problemWith(times, words)) return;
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
        name={t.name}
        note={
          <Marked text={t.nameHint[language](CALL_LANGUAGE[language].them)}>
            {(like) => <span lang={language}>{like}</span>}
          </Marked>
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
        title={t.callLanguage}
        value={language}
        offered={me?.call_languages ?? [language]}
        onChange={setLanguage}
      />
      <Row name={t.relation}>
        <select
          required
          value={relation}
          onChange={(event) => setRelation(event.target.value)}
          className={field}
        >
          <option value="" disabled>
            {t.choose}
          </option>
          {RELATIONS.map((one) => (
            <option key={one} value={one}>
              {relationName(one, words)}
            </option>
          ))}
          <option value={OTHER}>{t.someoneElse}</option>
        </select>
      </Row>
      {relation === OTHER && (
        <Row name={t.whoAreThey} note={t.whoAreTheyHint}>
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
      <Row name={t.age}>
        <select
          required
          value={adult}
          onChange={(event) => setAdult(event.target.value)}
          className={field}
        >
          <option value="" disabled>
            {t.choose}
          </option>
          <option value="true">{t.adult}</option>
          <option value="false">{t.minor}</option>
        </select>
      </Row>
      {!short && (
        <>
          <Row
            name={t.lastTalked}
            note={person ? t.lastTalkedKeep : t.lastTalkedUnknown}
          >
            <input name="last_talked_on" type="date" className={field} />
          </Row>
          <Row name={t.howOften}>
            <select name="every_days" defaultValue={every} className={field}>
              {choices.map((count) => (
                <option key={count} value={count}>
                  {t.every(count)}
                </option>
              ))}
            </select>
          </Row>
        </>
      )}
      <Row
        name={t.zone}
        note={zone && mine && !sameClock(zone) ? t.clockThere(clockIn(zone, undefined, words)) : undefined}
      >
        <select
          required
          value={zone}
          onChange={(event) => setZone(event.target.value)}
          className={field}
        >
          <option value="" disabled>
            {t.chooseZone}
          </option>
          <optgroup label={t.likely}>
            {likely.map((one) => (
              <option key={one} value={one}>
                {zoneText(one, mine, t)}
              </option>
            ))}
          </optgroup>
          <optgroup label={t.allZones}>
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
        <p className={hint}>{t.timesLater}</p>
      )}
      {asksTimes && (
        <fieldset className="flex min-w-0 flex-col gap-4">
          <legend className={`${label} mb-2`}>{t.times}</legend>
          <TimesEditor
            value={times}
            onChange={(changed) => {
              setTimes(changed);
              setChecked(false);
            }}
            zone={zone}
          />
          <p className={hint}>{t.timesNotSure}</p>
        </fieldset>
      )}
      {!short && (
        <>
          <Row
            name={t.opens}
            note={
              chosen && !chosen.recorded
                ? me?.styles.some((one) => one.recorded)
                  ? t.otherVoiceUsed
                  : t.aiVoiceUsed
                : undefined
            }
          >
            <select
              value={style}
              onChange={(event) => setStyle(event.target.value as Style)}
              className={field}
            >
              {(Object.keys(words.styles) as Style[]).map((one) => (
                <option key={one} value={one}>
                  {words.styles[one]}
                </option>
              ))}
            </select>
          </Row>
        </>
      )}
      {adult === "true" &&
        (person?.mood_refused ? (
          <p className={hint}>{t.moodRefused}</p>
        ) : (
          <label className="flex items-start gap-4 text-xl">
            <input
              name="mood_enabled"
              type="checkbox"
              defaultChecked={person?.mood_enabled ?? true}
              className="mt-1 size-6 shrink-0 accent-accent"
            />
            <span>
              {t.noteMood}
              <span className={`block ${hint}`}>{t.noteMoodHint}</span>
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

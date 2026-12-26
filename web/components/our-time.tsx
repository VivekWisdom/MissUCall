"use client";

import { useEffect, useState } from "react";
import { api, limitReached, useLoad } from "@/lib/api";
import { dayHeading } from "@/lib/calendar";
import { clockText, dateIn, laterDate, ownZone } from "@/lib/times";
import { card, field, hint, label, quiet, secondary } from "@/lib/ui";
import { useWords } from "./screens";

const LAST_DAY = 366; // as in core/reminders.py

type Offer = { date: string; time: string; moved: boolean };
type Fits = { suits: boolean | null; outside_hours: boolean };

/** After the two have talked: the same time next week. It only makes a reminder. */
export function OurTime({ person }: { person: { id: number } }) {
  const words = useWords();
  const t = words.ourTime;
  const path = `/api/people/${person.id}`;
  const zone = encodeURIComponent(ownZone());
  const { data: offer } = useLoad<Offer | null>(`${path}/same-time?timezone=${zone}`);
  const [chosen, setChosen] = useState<{ date: string; time: string } | null>(null);
  const [fits, setFits] = useState<Fits | null>(null);
  const [saved, setSaved] = useState<number | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const { date, time } = chosen ?? offer ?? { date: "", time: "" };

  useEffect(() => {
    if (!date || !time) return;
    let active = true;
    api<Fits>(`${path}/fits?timezone=${zone}&date=${date}&time=${time}`)
      .then((found) => active && setFits(found))
      .catch(() => active && setFits(null)); // it is only a hint
    return () => {
      active = false;
    };
  }, [path, zone, date, time]);

  if (!offer) return null; // nothing to offer, or it didn't load: the calendar has the same form
  const when = date && time && `${dayHeading(date, words)} · ${clockText(time, words)}`;

  async function save() {
    setBusy(true);
    setError(null);
    try {
      const json = { person_id: person.id, date, time, timezone: ownZone(), repeat: "weekly" };
      setSaved((await api<{ id: number }>("/api/reminders", { method: "POST", json })).id);
    } catch (reason) {
      setError(limitReached(reason, words) ?? words.didntSave);
    } finally {
      setBusy(false);
    }
  }

  if (saved !== null) {
    return (
      <section className={`${card} flex flex-col gap-3`}>
        <p className="text-2xl font-semibold">{when}</p>
        <p role="status" className="text-xl">
          {t.saved}
        </p>
        <a href={`/api/reminders/${saved}/file`} className={secondary}>
          {words.calendar.toPhone}
        </a>
        <p className={hint}>{words.calendar.never}</p>
      </section>
    );
  }

  const today = dateIn(ownZone());
  return (
    <section className={`${card} flex flex-col gap-4`}>
      <h2 className="text-2xl font-semibold">{t.ask}</h2>
      {chosen ? (
        <div className="grid gap-4 sm:grid-cols-2">
          <label className="flex min-w-0 flex-col gap-2">
            <span className={label}>{words.calendar.day}</span>
            <input
              type="date"
              className={field}
              value={date}
              min={today}
              max={laterDate(today, LAST_DAY)}
              onChange={(event) => setChosen({ date: event.target.value, time })}
            />
          </label>
          <label className="flex min-w-0 flex-col gap-2">
            <span className={label}>{words.calendar.time}</span>
            <input
              type="time"
              className={field}
              value={time}
              onChange={(event) => setChosen({ date, time: event.target.value })}
            />
          </label>
        </div>
      ) : (
        <p className="text-xl">{when}</p>
      )}
      {!chosen && offer.moved && <p className={hint}>{t.nearest}</p>}
      {fits?.outside_hours ? (
        <p className={hint}>{words.calendar.outside}</p>
      ) : (
        fits?.suits === false && <p className={hint}>{t.unusual}</p>
      )}
      {error && (
        <p role="alert" className="text-xl text-danger">
          {error}
        </p>
      )}
      <button type="button" onClick={save} disabled={busy || !when} className={secondary}>
        {t.yes}
      </button>
      {!chosen && (
        <button type="button" onClick={() => setChosen({ date, time })} className={quiet}>
          {t.other}
        </button>
      )}
    </section>
  );
}

"use client";

import { CLOSES, DAYS, dateIn, forYou, laterDate, nextDate, OPENS, type Times } from "@/lib/times";
import { field, hint, label, quiet, secondary } from "@/lib/ui";

type Props = {
  value: Times;
  onChange: (value: Times) => void;
  /** Where they live, or empty until it's chosen. */
  zone: string;
};

const card = "flex min-w-0 flex-col gap-4 rounded-2xl border-2 border-foreground/20 p-3";
const day =
  "flex min-h-12 cursor-pointer items-center justify-center rounded-xl border-2 border-foreground/20 text-lg font-semibold has-checked:border-accent has-checked:bg-accent has-checked:text-white has-focus-visible:outline-4 has-focus-visible:outline-offset-2 has-focus-visible:outline-foreground";
const ALL = DAYS.map((_, at) => at);

function Pick({
  name,
  type,
  value,
  min,
  max,
  onChange,
}: {
  name: string;
  type: "date" | "time";
  value: string;
  min?: string;
  max?: string;
  onChange: (value: string) => void;
}) {
  return (
    <label className="flex min-w-0 flex-1 flex-col gap-1">
      <span className="text-lg">{name}</span>
      <input
        type={type}
        required
        value={value}
        min={min}
        max={max}
        onChange={(event) => onChange(event.target.value)}
        className={`${field} min-w-0 px-2!`}
      />
    </label>
  );
}

/** Used for the usual times and the one-off ones, which both have a from and a to. */
function Clocks<T extends { from: string; to: string }>({
  time,
  onChange,
}: {
  time: T;
  onChange: (time: T) => void;
}) {
  const limits = { type: "time", min: OPENS, max: CLOSES } as const;
  return (
    <div className="flex gap-2">
      <Pick {...limits} name="From" value={time.from} onChange={(from) => onChange({ ...time, from })} />
      <Pick {...limits} name="To" value={time.to} onChange={(to) => onChange({ ...time, to })} />
    </div>
  );
}

function Mine({ text }: { text: string | null }) {
  return text && <p className={hint}>{text}</p>;
}

/** Nothing is filled in beforehand, so that no time is ever a guess. */
export function TimesEditor({ value, onChange, zone }: Props) {
  function change<K extends keyof Times>(kind: K, at: number, to?: Times[K][number]) {
    const list: Times[K][number][] = [...value[kind]];
    list.splice(at, 1, ...(to ? [to] : []));
    onChange({ ...value, [kind]: list });
  }
  const today = zone ? dateIn(zone) : undefined;
  const lastDate = today && laterDate(today, 365);

  return (
    <div className="flex flex-col gap-6">
      <p className={hint}>
        Ask them: “Which days and times suit you for a call?” Use the time where they live, between 9
        AM and 8 PM.
      </p>

      <section className="flex flex-col gap-3">
        <h3 className={label}>Usual times</h3>
        {value.usual.map((time, at) => (
          <fieldset key={at} className={card}>
            <legend className="sr-only">Usual time {at + 1}</legend>
            <div className="grid grid-cols-4 gap-2">
              {DAYS.map((name, one) => (
                <label key={name} className={day}>
                  <input
                    type="checkbox"
                    className="sr-only"
                    checked={time.days.includes(one)}
                    onChange={(event) =>
                      change("usual", at, {
                        ...time,
                        days: event.target.checked
                          ? [...time.days, one].sort()
                          : time.days.filter((other) => other !== one),
                      })
                    }
                  />
                  {name}
                </label>
              ))}
              <label className={day}>
                <input
                  type="checkbox"
                  className="sr-only"
                  checked={time.days.length === ALL.length}
                  onChange={(event) =>
                    change("usual", at, { ...time, days: event.target.checked ? ALL : [] })
                  }
                />
                All
              </label>
            </div>
            <Clocks time={time} onChange={(to) => change("usual", at, to)} />
            {zone && <Mine text={forYou(nextDate(time.days, zone), time, zone)} />}
            <button type="button" className={quiet} onClick={() => change("usual", at)}>
              Remove this time
            </button>
          </fieldset>
        ))}
        <button
          type="button"
          className={secondary}
          onClick={() => change("usual", value.usual.length, { days: [], from: "", to: "" })}
        >
          {value.usual.length ? "Add another usual time" : "Add a usual time"}
        </button>
      </section>

      <section className="flex flex-col gap-3">
        <h3 className={label}>Just once</h3>
        {value.once.map((time, at) => (
          <fieldset key={at} className={card}>
            <legend className="sr-only">One-off time {at + 1}</legend>
            <Pick
              name="Date"
              type="date"
              value={time.date}
              min={today}
              max={lastDate}
              onChange={(date) => change("once", at, { ...time, date })}
            />
            <Clocks time={time} onChange={(to) => change("once", at, to)} />
            {zone && <Mine text={forYou(time.date, time, zone)} />}
            <button type="button" className={quiet} onClick={() => change("once", at)}>
              Remove this time
            </button>
          </fieldset>
        ))}
        <button
          type="button"
          className={secondary}
          onClick={() => change("once", value.once.length, { date: "", from: "", to: "" })}
        >
          Add a one-off time
        </button>
      </section>

      <section className="flex flex-col gap-3">
        <h3 className={label}>Dates to avoid</h3>
        {value.away.map((dates, at) => (
          <fieldset key={at} className={card}>
            <legend className="sr-only">Dates to avoid {at + 1}</legend>
            <Pick
              name="First day"
              type="date"
              value={dates.from}
              max={lastDate}
              onChange={(from) => change("away", at, { ...dates, from })}
            />
            <Pick
              name="Last day"
              type="date"
              value={dates.to}
              min={dates.from || today}
              max={lastDate}
              onChange={(to) => change("away", at, { ...dates, to })}
            />
            <button type="button" className={quiet} onClick={() => change("away", at)}>
              Remove these dates
            </button>
          </fieldset>
        ))}
        <button
          type="button"
          className={secondary}
          onClick={() => change("away", value.away.length, { from: "", to: "" })}
        >
          Add dates to avoid
        </button>
      </section>
    </div>
  );
}

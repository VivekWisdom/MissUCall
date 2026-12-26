"use client";

import {
  CLOSES,
  dateIn,
  dayNames,
  forYou,
  laterDate,
  nextDate,
  OPENS,
  type Times,
  type Usual,
} from "@/lib/times";
import { field, hint, label, quiet, secondary } from "@/lib/ui";
import { useWords } from "./screens";


type Props = {
  value: Times;
  onChange: (value: Times) => void;
  /** Where they live, or empty until it's chosen. */
  zone: string;
};

const card = "flex min-w-0 flex-col gap-4 rounded-2xl border-2 border-foreground/20 p-3";
const day =
  "flex min-h-12 cursor-pointer items-center justify-center rounded-xl border-2 border-foreground/20 text-lg font-semibold max-[359px]:in-[[lang=bn]]:text-sm has-checked:border-accent has-checked:bg-accent has-checked:text-white has-focus-visible:outline-4 has-focus-visible:outline-offset-2 has-focus-visible:outline-foreground";
const ALL = [0, 1, 2, 3, 4, 5, 6];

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
  anyHour,
  onChange,
}: {
  time: T;
  anyHour?: boolean;
  onChange: (time: T) => void;
}) {
  const t = useWords().timesEditor;
  const hours = anyHour ? {} : { min: OPENS, max: CLOSES };
  const limits = { type: "time", ...hours } as const;
  return (
    <div className="flex gap-2">
      <Pick {...limits} name={t.from} value={time.from} onChange={(from) => onChange({ ...time, from })} />
      <Pick {...limits} name={t.to} value={time.to} onChange={(to) => onChange({ ...time, to })} />
    </div>
  );
}

function Mine({ text }: { text: string | null }) {
  return text && <p className={hint}>{text}</p>;
}

/** The usual times alone. Someone who makes calls may do so at any hour of their own day. */
export function UsualTimes({
  value,
  onChange,
  zone,
  anyHour,
}: {
  value: Usual;
  onChange: (value: Usual) => void;
  zone?: string;
  anyHour?: boolean;
}) {
  const words = useWords();
  const t = words.timesEditor;
  function change(at: number, to?: Usual[number]) {
    const list = [...value];
    list.splice(at, 1, ...(to ? [to] : []));
    onChange(list);
  }
  return (
    <>
      {value.map((time, at) => (
        <fieldset key={at} className={card}>
          <legend className="sr-only">{t.usualNumber(at + 1)}</legend>
          <div className="grid grid-cols-4 gap-2">
            {dayNames(words).map((name, one) => (
              <label key={name} className={day}>
                <input
                  type="checkbox"
                  className="sr-only"
                  checked={time.days.includes(one)}
                  onChange={(event) =>
                    change(at, {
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
                  change(at, { ...time, days: event.target.checked ? ALL : [] })
                }
              />
              {t.allDays}
            </label>
          </div>
          <Clocks anyHour={anyHour} time={time} onChange={(to) => change(at, to)} />
          {zone && <Mine text={forYou(nextDate(time.days, zone), time, zone, words)} />}
          <button type="button" className={quiet} onClick={() => change(at)}>
            {t.remove}
          </button>
        </fieldset>
      ))}
      <button
        type="button"
        className={secondary}
        onClick={() => change(value.length, { days: [], from: "", to: "" })}
      >
        {value.length ? t.addAnotherUsual : t.addUsual}
      </button>
    </>
  );
}

/** Nothing is filled in beforehand, so that no time is ever a guess. */
export function TimesEditor({ value, onChange, zone }: Props) {
  const words = useWords();
  const t = words.timesEditor;
  function change<K extends keyof Times>(kind: K, at: number, to?: Times[K][number]) {
    const list: Times[K][number][] = [...value[kind]];
    list.splice(at, 1, ...(to ? [to] : []));
    onChange({ ...value, [kind]: list });
  }
  const today = zone ? dateIn(zone) : undefined;
  const lastDate = today && laterDate(today, 365);

  return (
    <div className="flex flex-col gap-6">
      <p className={hint}>{t.ask}</p>

      <section className="flex flex-col gap-3">
        <h3 className={label}>{t.usual}</h3>
        <UsualTimes value={value.usual} onChange={(usual) => onChange({ ...value, usual })} zone={zone} />
      </section>

      <section className="flex flex-col gap-3">
        <h3 className={label}>{t.once}</h3>
        {value.once.map((time, at) => (
          <fieldset key={at} className={card}>
            <legend className="sr-only">{t.onceNumber(at + 1)}</legend>
            <Pick
              name={t.date}
              type="date"
              value={time.date}
              min={today}
              max={lastDate}
              onChange={(date) => change("once", at, { ...time, date })}
            />
            <Clocks time={time} onChange={(to) => change("once", at, to)} />
            {zone && <Mine text={forYou(time.date, time, zone, words)} />}
            <button type="button" className={quiet} onClick={() => change("once", at)}>
              {t.remove}
            </button>
          </fieldset>
        ))}
        <button
          type="button"
          className={secondary}
          onClick={() => change("once", value.once.length, { date: "", from: "", to: "" })}
        >
          {t.addOnce}
        </button>
      </section>

      <section className="flex flex-col gap-3">
        <h3 className={label}>{t.away}</h3>
        {value.away.map((dates, at) => (
          <fieldset key={at} className={card}>
            <legend className="sr-only">{t.awayNumber(at + 1)}</legend>
            <Pick
              name={t.firstDay}
              type="date"
              value={dates.from}
              max={lastDate}
              onChange={(from) => change("away", at, { ...dates, from })}
            />
            <Pick
              name={t.lastDay}
              type="date"
              value={dates.to}
              min={dates.from || today}
              max={lastDate}
              onChange={(to) => change("away", at, { ...dates, to })}
            />
            <button type="button" className={quiet} onClick={() => change("away", at)}>
              {t.removeDates}
            </button>
          </fieldset>
        ))}
        <button
          type="button"
          className={secondary}
          onClick={() => change("away", value.away.length, { from: "", to: "" })}
        >
          {t.addDates}
        </button>
      </section>
    </div>
  );
}

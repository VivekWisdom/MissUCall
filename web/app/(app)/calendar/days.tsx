"use client";

import { useState } from "react";
import { useWords } from "@/components/screens";
import {
  daysOf,
  laterMonth,
  MONTHS_AHEAD,
  MONTHS_BACK,
  weekFrom,
  weekOf,
  WEEKS_AHEAD,
  WEEKS_BACK,
} from "@/lib/calendar";
import { dateText, dayNames, monthText } from "@/lib/times";
import { heading } from "@/lib/ui";
import { Slider } from "./slider";

/** What a day shows before it is opened. */
export type Marks = {
  reminder: boolean;
  others: boolean; // someone else's turn
  suggested: boolean;
  talked: boolean;
  names: string[];
};

type Props = {
  day: string; // the chosen one. It decides which week and month show
  today: string;
  marks: (day: string) => Marks;
  onDay: (day: string) => void;
};

const ROW = 3.25; // the height of a week in the month, in rem

/** A week from today on, to swipe through. The name of the month opens all of it. */
export function Days({ day, today, marks, onDay }: Props) {
  const words = useWords();
  const [whole, setWhole] = useState(false);
  const names = dayNames(words);
  // Malayalam has the longest names, which would touch each other.
  const small = words.language === "ml" ? "text-xs" : "text-sm";
  const months = Array.from({ length: MONTHS_BACK + 1 + MONTHS_AHEAD }, (_, n) =>
    laterMonth(today.slice(0, 7), n - MONTHS_BACK),
  );

  /** Swiping there opens today, the first day with something on it, or the first of all. */
  function open(dates: string[]) {
    const first = dates.find((date) => marks(date).names.length);
    onDay(dates.includes(today) ? today : (first ?? dates[0]));
  }

  const one = (date: string) => ({
    date,
    marks: marks(date),
    chosen: date === day,
    isToday: date === today,
    onChoose: () => onDay(date),
  });

  const month = (
    <h1 className={heading}>
      <button
        type="button"
        aria-expanded={whole}
        onClick={() => setWhole(!whole)}
        className="flex min-h-12 items-center gap-2 rounded-lg text-left focus-visible:outline-4 focus-visible:outline-foreground"
      >
        <span aria-live="polite">{monthText(day.slice(0, 7), words)}</span>
        <span className="sr-only">. {words.calendar.whole}</span>
        <svg
          viewBox="0 0 24 24"
          aria-hidden
          className={`size-5 shrink-0 fill-none stroke-current stroke-3 motion-safe:transition-transform ${whole ? "rotate-180" : ""}`}
        >
          <polyline points="5 9 12 16 19 9" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
      </button>
    </h1>
  );

  if (!whole) {
    return (
      <Slider
        title={month}
        at={weekOf(day, today) + WEEKS_BACK}
        count={WEEKS_BACK + 1 + WEEKS_AHEAD}
        height="5.5rem"
        onPage={(n) => open(weekFrom(today, n - WEEKS_BACK))}
        page={(n) => (
          <div className="grid h-full grid-cols-7">
            {weekFrom(today, n - WEEKS_BACK).map((date) => (
              <Day key={date} {...one(date)}>
                <span
                  className={`${small} ${date === today ? "font-bold text-accent" : "text-muted"}`}
                >
                  {date === today
                    ? words.nav.today
                    : names[(new Date(date).getUTCDay() + 6) % 7]}
                </span>
              </Day>
            ))}
          </div>
        )}
      />
    );
  }

  const at = months.indexOf(day.slice(0, 7));
  return (
    <Slider
      title={month}
      above={
        <div aria-hidden className={`grid grid-cols-7 text-center text-muted ${small}`}>
          {[names[6], ...names.slice(0, 6)].map((name) => (
            <span key={name}>{name}</span>
          ))}
        </div>
      }
      at={at}
      count={months.length}
      height={`${Math.ceil(daysOf(months[at]).length / 7) * ROW}rem`}
      onPage={(n) => open(daysOf(months[n]).filter((date) => date !== null))}
      page={(n) => (
        <div style={{ gridAutoRows: `${ROW}rem` }} className="grid grid-cols-7">
          {daysOf(months[n]).map(
            (date, cell) => date && <Day key={date} {...one(date)} column={(cell % 7) + 1} />,
          )}
        </div>
      )}
    />
  );
}

type DayProps = {
  date: string;
  column?: number;
  marks: Marks;
  chosen: boolean;
  isToday: boolean;
  onChoose: () => void;
  children?: React.ReactNode;
};

function Day({ date, column, marks, chosen, isToday, onChoose, children }: DayProps) {
  const words = useWords();
  const look = chosen
    ? "bg-accent font-semibold text-white"
    : `${marks.talked ? "bg-accent/15" : ""} ${isToday ? "font-bold text-accent ring-2 ring-accent" : ""}`;
  return (
    <button
      type="button"
      onClick={onChoose}
      aria-pressed={chosen}
      aria-current={isToday ? "date" : undefined}
      aria-label={[dateText(date, words), ...marks.names].join(", ")}
      style={{ gridColumnStart: column }}
      className="flex flex-col items-center justify-center gap-0.5 rounded-xl focus-visible:outline-4 focus-visible:-outline-offset-4 focus-visible:outline-foreground"
    >
      {children}
      <span className={`flex size-9 items-center justify-center rounded-full text-xl ${look}`}>
        {new Intl.NumberFormat(words.locale).format(Number(date.slice(8)))}
      </span>
      <span className="flex h-2 items-center gap-1">
        {marks.reminder && <i className="size-2 rounded-full bg-accent" />}
        {marks.others && <i className="size-2 rounded-full bg-foreground/30" />}
        {marks.suggested && <i className="size-2 rounded-full border-2 border-accent" />}
      </span>
    </button>
  );
}

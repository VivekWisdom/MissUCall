"use client";

import { useLayoutEffect, useRef } from "react";
import { Chevron } from "@/components/chevron";
import { useWords } from "@/components/screens";
import { daysOf, laterMonth, MONTHS_AHEAD, MONTHS_BACK } from "@/lib/calendar";
import { dateText, dayNames, monthText } from "@/lib/times";
import { title } from "@/lib/ui";

/** What a day shows before it is opened. */
export type Marks = { reminder: boolean; suggested: boolean; talked: boolean; names: string[] };

type Props = {
  day: string; // the chosen one. Its month is the one on show
  today: string;
  marks: (day: string) => Marks;
  onDay: (day: string) => void;
  onMonth: (month: string) => void;
};

const ROW = 3.25; // the height of a week, in rem

const arrow =
  "flex size-12 items-center justify-center rounded-full text-3xl leading-none disabled:opacity-30 focus-visible:outline-4 focus-visible:outline-foreground";

/** One month at a time. The rest are beside it, to swipe to. */
export function MonthGrid({ day, today, marks, onDay, onMonth }: Props) {
  const words = useWords();
  const t = words.calendar;
  const strip = useRef<HTMLDivElement>(null);
  const goal = useRef<number | null>(null); // so that two quick presses go two months on
  const months = Array.from({ length: MONTHS_BACK + 1 + MONTHS_AHEAD }, (_, n) =>
    laterMonth(today.slice(0, 7), n - MONTHS_BACK),
  );
  const at = months.indexOf(day.slice(0, 7));
  const names = dayNames(words);

  /** The month that fills most of the strip. */
  const showing = (box: HTMLElement) => Math.round(box.scrollLeft / (box.clientWidth || 1));

  useLayoutEffect(() => {
    const box = strip.current;
    if (!box) return;
    const place = () => {
      box.scrollLeft = at * box.clientWidth;
    };
    if (showing(box) !== at) place();
    // A phone turned on its side would otherwise land on another month.
    window.addEventListener("resize", place);
    return () => window.removeEventListener("resize", place);
  }, [at]);

  function go(by: number) {
    const box = strip.current;
    if (!box) return;
    goal.current = Math.min(Math.max((goal.current ?? at) + by, 0), months.length - 1);
    const still = matchMedia("(prefers-reduced-motion: reduce)").matches;
    box.scrollTo({
      left: goal.current * box.clientWidth,
      behavior: still ? "instant" : "smooth",
    });
  }

  function scrolled(box: HTMLElement) {
    if (!box.clientWidth) return; // the page is hidden
    const now = showing(box);
    if (goal.current === now) goal.current = null;
    if (now !== at && months[now]) onMonth(months[now]);
  }

  return (
    <section className="flex flex-col gap-2">
      <header className="flex items-center gap-1">
        <h1 aria-live="polite" className={`${title} flex-1 text-3xl!`}>
          {monthText(months[at], words)}
        </h1>
        <button
          type="button"
          aria-label={t.earlier}
          disabled={at === 0}
          onClick={() => go(-1)}
          className={arrow}
        >
          <Chevron back />
        </button>
        <button
          type="button"
          aria-label={t.later}
          disabled={at === months.length - 1}
          onClick={() => go(1)}
          className={arrow}
        >
          <Chevron />
        </button>
      </header>
      <div
        aria-hidden
        // Malayalam has the longest names, which would touch each other.
        className={`grid grid-cols-7 text-center text-muted ${words.language === "ml" ? "text-xs" : "text-sm"}`}
      >
        {[names[6], ...names.slice(0, 6)].map((name) => (
          <span key={name}>{name}</span>
        ))}
      </div>
      <div
        ref={strip}
        onScroll={(event) => scrolled(event.currentTarget)}
        onPointerDown={() => {
          goal.current = null;
        }}
        style={{ height: `${Math.ceil(daysOf(months[at]).length / 7) * ROW}rem` }}
        className="flex snap-x snap-mandatory [scrollbar-width:none] overflow-x-auto overflow-y-hidden overscroll-x-contain motion-safe:transition-[height]"
      >
        {months.map((month, n) => (
          <div
            key={month}
            inert={n !== at}
            style={{ gridAutoRows: `${ROW}rem` }}
            className="grid w-full shrink-0 snap-center snap-always grid-cols-7 content-start"
          >
            {Math.abs(n - at) < 2 &&
              daysOf(month).map(
                (date, cell) =>
                  date && (
                    <Day
                      key={date}
                      date={date}
                      column={(cell % 7) + 1}
                      marks={marks(date)}
                      chosen={date === day}
                      isToday={date === today}
                      onChoose={() => onDay(date)}
                    />
                  ),
              )}
          </div>
        ))}
      </div>
    </section>
  );
}

type DayProps = {
  date: string;
  column: number;
  marks: Marks;
  chosen: boolean;
  isToday: boolean;
  onChoose: () => void;
};

function Day({ date, column, marks, chosen, isToday, onChoose }: DayProps) {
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
      <span className={`flex size-9 items-center justify-center rounded-full text-xl ${look}`}>
        {new Intl.NumberFormat(words.locale).format(Number(date.slice(8)))}
      </span>
      <span className="flex h-2 items-center gap-1">
        {marks.reminder && <i className="size-2 rounded-full bg-accent" />}
        {marks.suggested && <i className="size-2 rounded-full border-2 border-accent" />}
      </span>
    </button>
  );
}

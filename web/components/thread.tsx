"use client";

import { useEffect, useRef, useState } from "react";
import { useLoad } from "@/lib/api";
import { dayHeading } from "@/lib/calendar";
import { langOf } from "@/lib/languages";
import type { Person } from "@/lib/people";
import { CHARMS, layout, type Point, WIDTH } from "@/lib/thread";
import { dateIn, laterDate, ownZone } from "@/lib/times";
import { card, heading, hint } from "@/lib/ui";
import { Cup } from "./landing/string-phone";
import { useWords } from "./screens";

type Bead = { date: string; lines: string[] };

const COLOURS = ["#b8321f", "#e58a3c", "#f2b134", "#ffffff", "#1f6b4f"];
const INK = "#2b211b";
const EXAMPLE_DAYS = [44, 36, 29, 21, 15, 12];

type Props = {
  person: Person;
  samples: string[];
  /** Changes when a talk or a kept line does, so that the beads are read again. */
  version: string;
};

/** A bead for each day the user and this person really talked. */
export function Thread({ person, samples, version }: Props) {
  const words = useWords();
  const zone = encodeURIComponent(ownZone());
  const { data, reload } = useLoad<Bead[]>(`/api/people/${person.id}/thread?timezone=${zone}`);
  const read = useRef(version);
  useEffect(() => {
    if (read.current === version) return;
    read.current = version;
    reload();
  }, [version, reload]);
  if (!data) return null; // a decoration: the rest of the page works without it
  const today = dateIn(ownZone());
  const beads = person.is_practice
    ? EXAMPLE_DAYS.map((ago, i) => ({
        date: laterDate(today, -ago),
        lines: i % 2 ? samples.slice(i >> 1, (i >> 1) + 1) : [],
      }))
    : data;
  return (
    <section className="flex flex-col gap-4">
      <h2 className={heading}>
        {words.thread.title}
        {person.is_practice && (
          <span className={`${hint} font-normal`}> · {words.person.sample}</span>
        )}
      </h2>
      <Strung key={beads.length} beads={beads} name={person.name} />
      <p className={hint}>
        {person.is_practice
          ? words.thread.example
          : beads.length
            ? words.thread.each
            : words.thread.empty}
      </p>
    </section>
  );
}

function Strung({ beads, name }: { beads: Bead[]; name: string }) {
  const words = useWords();
  const newestKept = beads.findLastIndex((bead) => bead.lines.length > 0);
  const [open, setOpen] = useState(newestKept < 0 ? beads.length - 1 : newestKept);
  const { string, points, height, theirs, mine } = layout(beads.length);
  const across = (x: number) => `${(x / WIDTH) * 100}%`;
  const down = (y: number) => `${(y / height) * 100}%`;
  const shown = beads[open];

  return (
    <>
      <div className="relative w-full max-w-md" style={{ aspectRatio: `${WIDTH} / ${height}` }}>
        <svg viewBox={`0 0 ${WIDTH} ${height}`} aria-hidden className="absolute inset-0 size-full">
          <path d={string} className="thread-core" />
          <path d={string} className="thread-twist" />
          {points.map((at, i) => (
            <g key={beads[i].date}>
              <Charm kind={CHARMS[i + 1]} at={at} />
              {i === open && (
                <circle cx={at.x} cy={at.y} r="19" fill="none" stroke={INK} strokeWidth="3" />
              )}
              <circle
                cx={at.x}
                cy={at.y}
                r="13.5"
                fill={COLOURS[i % COLOURS.length]}
                stroke={INK}
                strokeOpacity="0.35"
                strokeWidth="2"
              />
              <circle cx={at.x - 4} cy={at.y - 5} r="3" fill="#fff" opacity="0.7" />
              {beads[i].lines.length > 0 && <circle cx={at.x} cy={at.y} r="4.5" fill={INK} />}
            </g>
          ))}
        </svg>
        <End y={mine.y} name={words.thread.you} colour="text-white" {...{ across, down }} />
        <End
          y={theirs.y}
          name={name}
          colour="text-[#e0ab74]"
          onRight={theirs.onRight}
          {...{ across, down }}
        />
        {points.map((at, i) => (
          <button
            key={beads[i].date}
            type="button"
            aria-label={dayHeading(beads[i].date, words)}
            aria-pressed={i === open}
            onClick={() => setOpen(i)}
            className="absolute size-11 -translate-1/2 rounded-full focus-visible:outline-4 focus-visible:outline-foreground"
            style={{ left: across(at.x), top: down(at.y) }}
          />
        ))}
      </div>
      {shown && (
        <div aria-live="polite" className={`${card} flex flex-col gap-2`}>
          <p className="text-xl font-semibold">{dayHeading(shown.date, words)}</p>
          {shown.lines.map((line) => (
            <p key={line} lang={langOf(line)} className="text-xl wrap-anywhere">
              {line}
            </p>
          ))}
        </div>
      )}
    </>
  );
}

type EndProps = {
  y: number;
  name: string;
  colour: string;
  onRight?: boolean;
  across: (x: number) => string;
  down: (y: number) => string;
};

/** One of the two cups, with whose it is. */
function End({ y, name, colour, onRight, across, down }: EndProps) {
  const side = onRight ? "right-0" : "left-0";
  return (
    <>
      <span
        aria-hidden
        className={`absolute -translate-y-1/2 drop-shadow-sm ${side}`}
        style={{ top: down(y), width: across(46) }}
      >
        <Cup flip={onRight} className={`w-full ${colour}`} />
      </span>
      <span
        className={`absolute max-w-[45%] truncate text-base text-muted ${side}`}
        style={{ top: down(y + 25) }}
      >
        {name}
      </span>
    </>
  );
}

function Charm({ kind, at: { x, y } }: { kind?: (typeof CHARMS)[number]; at: Point }) {
  if (!kind) return null;
  return (
    <g transform={`translate(${x} ${y + 12})`}>
      <path d="M0 0v10" stroke="#b8321f" strokeWidth="3" />
      {kind === "marigold" && (
        <>
          {Array.from({ length: 8 }, (_, i) => (
            <ellipse
              key={i}
              cy="12"
              rx="5"
              ry="8"
              fill={i % 2 ? "#f2b134" : "#f08a24"}
              transform={`rotate(${i * 45} 0 20)`}
            />
          ))}
          <circle cy="20" r="5" fill="#b8321f" />
        </>
      )}
      {kind === "bell" && (
        <>
          <path
            d="M-12 30q3-3 3-11a9 10 0 0 1 18 0q0 8 3 11z"
            fill="#f2b134"
            stroke="#8a5a34"
            strokeWidth="2"
          />
          <circle cy="33" r="4" fill="#8a5a34" />
        </>
      )}
      {kind === "mango" && (
        <>
          <path
            d="M1 9C13 8 15 20 9 28C4 35 -9 35 -12 26C-14 18 -8 10 1 9Z"
            fill="#f2a62b"
            stroke="#8a5a34"
            strokeWidth="2"
          />
          <path d="M1 9C5 2 12 2 16 5C12 10 6 11 1 9Z" fill="#1f6b4f" />
        </>
      )}
    </g>
  );
}

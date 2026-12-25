"use client";

import { useId, useRef } from "react";
import { INTRO_SECONDS, intro, still } from "@/lib/logo-motion";
import app from "../../../app.config.json";
import { Elephant } from "./elephant";
import { LETTERS, U_AT, WORDMARK } from "./shapes";
import { apply, useLogoMotion } from "./use-logo-motion";

const { x, y, width, height } = WORDMARK;
const BEFORE = LETTERS.filter(({ mid }) => mid < U_AT.mid).length;
/** How many letters stand between each one and the elephant. */
const NTH = LETTERS.map((_, at) => (at < BEFORE ? BEFORE - 1 - at : at - BEFORE));
const place = (dx = 0, dy = 0) =>
  `translate(${(U_AT.x + dx).toFixed(2)} ${(U_AT.y + dy).toFixed(2)}) scale(${U_AT.scale})`;

function frame(svg: SVGSVGElement, seconds: number) {
  if (seconds >= INTRO_SECONDS) {
    rest(svg);
    return false;
  }
  const now = intro(seconds);
  apply(svg, now.pose);
  // The U starts in the middle, and makes room for the letters.
  const drawn = 35 + 15 * Math.min(1, Math.max(0, (seconds - 2.1) * 6));
  const middle = x + width / 2 - (U_AT.x + drawn * U_AT.scale);
  svg
    .querySelector("[data-u]")
    ?.setAttribute("transform", place(middle * (1 - now.settle), 95 * (1 - now.rise)));
  svg.querySelectorAll("[data-letter]").forEach((letter, at) => {
    const { out, opacity } = now.letter(NTH[at]);
    const from = (U_AT.mid - LETTERS[at].mid) * 0.35 * (1 - out);
    letter.setAttribute("transform", `translate(${from.toFixed(2)} ${(14 * (1 - out)).toFixed(2)})`);
    letter.setAttribute("opacity", String(opacity));
  });
  svg.classList.remove("logo-wait");
}

function rest(svg: SVGSVGElement) {
  apply(svg, still("calm"));
  svg.querySelector("[data-u]")?.setAttribute("transform", place());
  svg.querySelectorAll("[data-letter]").forEach((letter) => {
    letter.setAttribute("transform", "translate(0 0)");
    letter.setAttribute("opacity", "1");
  });
  svg.classList.remove("logo-wait");
}

/** The wordmark, which plays once: a U rings, and turns out to be an elephant's trunk. */
export function OpeningWordmark({ className = "h-10" }: { className?: string }) {
  const id = useId();
  const root = useRef<SVGSVGElement>(null);
  useLogoMotion(root, frame, rest);

  return (
    <svg
      ref={root}
      viewBox={`${x} ${y} ${width} ${height}`}
      role="img"
      aria-label={app.name}
      className={`logo-wait shrink-0 overflow-visible ${className}`}
    >
      {LETTERS.map(({ d, mid }) => (
        <path key={mid} data-letter d={d} fill="currentColor" />
      ))}
      {/* The elephant comes up from behind the line that the letters stand on. */}
      <clipPath id={`${id}-floor`}>
        <rect x="-50" y="-200" width={width + 100} height="204" />
      </clipPath>
      <g clipPath={`url(#${id}-floor)`}>
        <g data-u transform={place()}>
          <Elephant
            at={still("calm")}
            line="currentColor"
            ground="var(--background)"
            ear="var(--logo-ear, var(--background))"
            id={id}
          />
        </g>
      </g>
    </svg>
  );
}

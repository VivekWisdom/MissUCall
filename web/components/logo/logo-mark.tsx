"use client";

import { useCallback, useId, useLayoutEffect, useRef, useState } from "react";
import { type LogoState, pose, still, WELCOME_SECONDS } from "@/lib/logo-motion";
import { Elephant } from "./elephant";
import { CREAM, GREEN } from "./shapes";
import { apply, useLogoMotion } from "./use-logo-motion";

/**
 * The logo as a square that shows how a call is going. The words beside it say the same, so
 * screen readers skip it. `left`, from 1 to 0, is how much time you still have to join. `moves` is
 * off where it only stands there.
 */
export function LogoMark({
  state = "calm",
  left = 1,
  moves = true,
  className = "size-32",
}: {
  state?: LogoState;
  left?: number;
  moves?: boolean;
  className?: string;
}) {
  const id = useId();
  const root = useRef<SVGSVGElement>(null);
  // React draws only this. From then on the motion sets the attributes.
  const [first] = useState(() => still(state, left));
  const [states, setStates] = useState<{ now: LogoState; before: LogoState }>({ now: state, before: state });
  if (states.now !== state) setStates({ now: state, before: states.now });
  const { now, before } = states;

  // The time left arrives once a second. Glide to it, and let the motion run on undisturbed.
  const goal = useRef(left);
  const shown = useRef(left);
  useLayoutEffect(() => {
    goal.current = left;
    // With less motion nothing glides, so the ear is set to it.
    const less = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (less && root.current) apply(root.current, still(now, left));
  }, [left, now]);

  const frame = useCallback(
    (svg: SVGSVGElement, seconds: number) => {
      if (!moves || (now === "welcome" && seconds >= WELCOME_SECONDS)) {
        apply(svg, still(now, goal.current));
        return false;
      }
      if (seconds === 0) shown.current = goal.current;
      shown.current += (goal.current - shown.current) * 0.06;
      apply(svg, pose(now, before, seconds, shown.current));
    },
    [now, before, moves],
  );
  const rest = useCallback((svg: SVGSVGElement) => apply(svg, still(now, goal.current)), [now]);
  useLogoMotion(root, frame, rest);

  return (
    <svg ref={root} viewBox="0 0 100 100" aria-hidden className={`shrink-0 ${className}`}>
      <clipPath id={`${id}-tile`}>
        <rect width="100" height="100" rx="23" />
      </clipPath>
      <g clipPath={`url(#${id}-tile)`}>
        <rect width="100" height="100" fill={GREEN} />
        <Elephant at={first} receiver={CREAM} ground={GREEN} id={id} />
      </g>
    </svg>
  );
}

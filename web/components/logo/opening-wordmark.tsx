"use client";

import { useRef } from "react";
import { type Attributes, CAUGHT, FINISHED, INTRO_SECONDS, intro } from "@/lib/logo-motion";
import { useLogoMotion } from "./use-logo-motion";
import { Wordmark } from "./wordmark";

function show(svg: SVGSVGElement, now: ReturnType<typeof intro>) {
  const set = (part: string, attributes: Attributes | Attributes[]) =>
    svg.querySelectorAll(`[data-${part}]`).forEach((element, nth) => {
      const values = Array.isArray(attributes) ? attributes[nth] : attributes;
      for (const name in values) element.setAttribute(name, String(values[name]));
    });
  set("icon", now.icon);
  set("letter", now.letters);
  set("thread", now.thread);
  set("bead", now.beads);
  svg.classList.remove("logo-wait");
}

const rest = (svg: SVGSVGElement) => show(svg, FINISHED);

function frame(svg: SVGSVGElement, seconds: number) {
  if (seconds < INTRO_SECONDS) return show(svg, intro(seconds));
  rest(svg);
  return false;
}

/**
 * The wordmark, which plays once: a thread drops from the first o, the last o catches it, and beads
 * run along it. Pointing at it or tapping it sends the beads again.
 */
export function OpeningWordmark({ icon, className = "" }: { icon?: boolean; className?: string }) {
  const root = useRef<SVGSVGElement>(null);
  const play = useLogoMotion(root, frame, rest);
  return (
    <Wordmark
      ref={root}
      icon={icon}
      onPointerEnter={() => play(CAUGHT)}
      className={`logo-wait overflow-visible ${className}`}
    />
  );
}

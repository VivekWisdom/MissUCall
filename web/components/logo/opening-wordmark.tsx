"use client";

import { useRef } from "react";
import { type Attributes, INTRO_SECONDS, intro } from "@/lib/logo-motion";
import { useLogoMotion } from "./use-logo-motion";
import { Wordmark } from "./wordmark";

function set(element: Element | null, attributes: Attributes) {
  for (const name in attributes) element?.setAttribute(name, String(attributes[name]));
}

function show(svg: SVGSVGElement, seconds: number) {
  const now = intro(seconds);
  set(svg.querySelector("[data-icon]"), now.icon);
  svg.querySelectorAll("[data-letter]").forEach((letter, nth) => set(letter, now.letters[nth]));
  set(svg.querySelector("[data-thread]"), now.thread);
  svg.classList.remove("logo-wait");
}

const rest = (svg: SVGSVGElement) => show(svg, 60); // long after everything is still

function frame(svg: SVGSVGElement, seconds: number) {
  if (seconds < INTRO_SECONDS) return show(svg, seconds);
  rest(svg);
  return false;
}

/** The wordmark, which plays once: a thread drops from the first o, and the last o catches it. */
export function OpeningWordmark({ icon, className = "" }: { icon?: boolean; className?: string }) {
  const root = useRef<SVGSVGElement>(null);
  useLogoMotion(root, frame, rest);
  return <Wordmark ref={root} icon={icon} className={`logo-wait overflow-visible ${className}`} />;
}

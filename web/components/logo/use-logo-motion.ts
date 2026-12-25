"use client";

import { type RefObject, useLayoutEffect } from "react";
import type { Pose } from "@/lib/logo-motion";

/** Sets a pose on the drawing itself, so React doesn't render on every frame. */
export function apply(root: Element, pose: Pose) {
  for (const element of root.querySelectorAll<SVGElement>("[data-part]")) {
    const attributes = pose[element.dataset.part as keyof Pose];
    for (const name in attributes) element.setAttribute(name, String(attributes[name]));
  }
}

/**
 * Calls `frame` with the seconds since the start until it returns false. `rest` draws the end
 * instead for people who asked for less motion, also if they change their mind while it runs.
 */
export function useLogoMotion(
  root: RefObject<SVGSVGElement | null>,
  frame: (svg: SVGSVGElement, seconds: number) => boolean | void,
  rest: (svg: SVGSVGElement) => void,
) {
  useLayoutEffect(() => {
    const svg = root.current;
    if (!svg) return;
    const less = window.matchMedia("(prefers-reduced-motion: reduce)");
    let next = 0;
    let start: number | undefined;
    const tick = (now: number) => {
      start ??= now;
      if (frame(svg, (now - start) / 1000) !== false) next = requestAnimationFrame(tick);
    };
    const run = () => {
      cancelAnimationFrame(next);
      if (less.matches) return rest(svg);
      frame(svg, 0);
      next = requestAnimationFrame(tick);
    };
    run();
    less.addEventListener("change", run);
    return () => {
      cancelAnimationFrame(next);
      less.removeEventListener("change", run);
    };
  }, [root, frame, rest]);
}

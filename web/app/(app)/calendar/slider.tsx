"use client";

import { type ReactNode, useLayoutEffect, useRef } from "react";
import { Chevron } from "@/components/chevron";
import { useWords } from "@/components/screens";

const arrow =
  "flex size-11 items-center justify-center rounded-full disabled:opacity-30 focus-visible:outline-4 focus-visible:outline-foreground";

type Props = {
  title: ReactNode;
  /** Between the title and the pages, and staying put. */
  above?: ReactNode;
  at: number;
  count: number;
  height: string;
  page: (n: number) => ReactNode;
  onPage: (n: number) => void;
};

/** One page at a time, with the rest beside it to swipe to. `at` decides which one shows. */
export function Slider({ title, above, at, count, height, page, onPage }: Props) {
  const t = useWords().calendar;
  const strip = useRef<HTMLDivElement>(null);
  const goal = useRef<number | null>(null); // so that two quick presses go two pages on

  /** The page that fills most of the strip. */
  const showing = (box: HTMLElement) => Math.round(box.scrollLeft / (box.clientWidth || 1));

  useLayoutEffect(() => {
    const box = strip.current;
    if (!box) return;
    const place = () => {
      box.scrollLeft = at * box.clientWidth;
    };
    if (showing(box) !== at) place();
    // A phone turned on its side would otherwise land on another page.
    window.addEventListener("resize", place);
    return () => window.removeEventListener("resize", place);
  }, [at, count]);

  function go(by: number) {
    const box = strip.current;
    if (!box) return;
    goal.current = Math.min(Math.max((goal.current ?? at) + by, 0), count - 1);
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
    if (now !== at && now >= 0 && now < count) onPage(now);
  }

  return (
    <section className="flex flex-col gap-2">
      <header className="flex items-center gap-1">
        <div className="min-w-0 flex-1">{title}</div>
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
          disabled={at === count - 1}
          onClick={() => go(1)}
          className={arrow}
        >
          <Chevron />
        </button>
      </header>
      {above}
      <div
        ref={strip}
        onScroll={(event) => scrolled(event.currentTarget)}
        onPointerDown={() => {
          goal.current = null;
        }}
        style={{ height }}
        className="flex snap-x snap-mandatory [scrollbar-width:none] overflow-x-auto overflow-y-hidden overscroll-x-contain motion-safe:transition-[height]"
      >
        {Array.from({ length: count }, (_, n) => (
          <div key={n} inert={n !== at} className="w-full shrink-0 snap-center snap-always">
            {Math.abs(n - at) < 2 && page(n)}
          </div>
        ))}
      </div>
    </section>
  );
}

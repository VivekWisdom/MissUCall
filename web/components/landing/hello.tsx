"use client";

import { useEffect, useState } from "react";
import app from "../../../app.config.json";
import { Held } from "./string-phone";
import { HELLOS } from "./words";

/**
 * The top of the page. The elephant says hello once in every language, ends where it began, and says
 * another whenever it's pressed.
 */
export function Hello({ children, ...held }: React.ComponentProps<typeof Held>) {
  const [said, setSaid] = useState(0);
  const [pressed, setPressed] = useState(0);
  const [lang, word] = HELLOS[said % HELLOS.length];

  useEffect(() => {
    if (pressed || matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const timers = HELLOS.map((_, at) => setTimeout(() => setSaid(at + 1), (at + 1) * 1800));
    return () => timers.forEach(clearTimeout);
  }, [pressed]);

  return (
    <div className="hops" data-hop={pressed ? 1 + (pressed % 2) : undefined}>
      <Held {...held}>
        {children}
        <span
          key={said}
          lang={lang}
          aria-hidden
          className="pop on-paper absolute right-[57%] bottom-5 origin-bottom-right rounded-3xl rounded-br-none px-4 py-2 text-xl font-semibold whitespace-nowrap md:right-[55%] md:bottom-14 md:px-6 md:py-3 md:text-3xl"
        >
          {word}
        </span>
        <button
          type="button"
          aria-label={`Say hello to ${app.name}`}
          onClick={() => {
            setPressed(pressed + 1);
            setSaid(said + 1);
          }}
          className="absolute bottom-0 left-[calc(50%-0.2*var(--elephant))] h-(--elephant) w-[calc(1.1*var(--elephant))] cursor-pointer rounded-3xl focus-visible:outline-4 focus-visible:-outline-offset-4 focus-visible:outline-foreground"
        />
      </Held>
    </div>
  );
}

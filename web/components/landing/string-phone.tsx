/**
 * The drawing behind the landing page: two cups on a string, which only work when it is tight.
 * While someone is missing, the elephant holds the string up in the middle. `--drop` in globals.css moves
 * both, so the elephant is always gone once the string is tight, and `--hop` makes both jump.
 */

import { Elephant } from "@/components/logo/elephant";
import { AMBER } from "@/components/logo/shapes";
import { HOLDING } from "@/lib/logo-motion";

/** Hangs from both ends, and is held up at 78 in the middle. */
const HELD = "M0 0 C3 70 24 122 50 78 C76 122 97 70 100 0";

function Strands({ d }: { d: string }) {
  return (
    <>
      <path d={d} className="thread-core" />
      <path d={d} className="thread-twist" />
    </>
  );
}

/** A cup with its mouth to the left and the string tied at the right. `flip` turns it round. */
export function Cup({ flip, className = "" }: { flip?: boolean; className?: string }) {
  return (
    <svg
      viewBox="0 0 100 100"
      aria-hidden
      className={`shrink-0 ${flip ? "-scale-x-100" : ""} ${className}`}
    >
      <path d="M16 6 L92 20 Q108 50 92 80 L16 94 Z" fill="currentColor" />
      <path d="M44 11.5 Q53 50 44 88.5 M66 15.5 Q74.5 50 66 84.5" className="cup-rib" />
      <ellipse cx="16" cy="50" rx="13" ry="44" fill="currentColor" />
      <ellipse cx="16" cy="50" rx="9" ry="37" className="cup-inside" />
    </svg>
  );
}

/**
 * Two cups with the string held up between them. `size` sets --cup, --hang and --jumbo, and the
 * floor that the elephant ducks behind is the bottom edge. What goes inside sits in the hanging string.
 */
export function Held({
  size,
  you,
  them,
  children,
}: {
  size: string;
  you: string;
  them: string;
  children?: React.ReactNode;
}) {
  return (
    <div className={`held relative w-full overflow-clip ${size}`}>
      <div aria-hidden className="absolute inset-x-0 top-0 flex items-start">
        <Cup className={`w-(--cup) ${you}`} />
        <span className="relative block h-0 min-w-0 flex-1 translate-y-[calc(var(--cup)/2)]">
          <svg
            viewBox="0 0 100 100"
            preserveAspectRatio="none"
            className="thread absolute inset-x-0 top-0 h-(--hang) w-full overflow-visible"
          >
            <Strands d={HELD} />
          </svg>
        </span>
        <Cup flip className={`w-(--cup) ${them}`} />
      </div>
      <svg viewBox="0 0 100 82" aria-hidden className="jumbo absolute bottom-0 overflow-visible">
        {/* The logo floats, but here the leg has to reach the floor, like the trunk. */}
        <rect x="74" y="66" width="20" height="16" rx="5" fill={AMBER} />
        <Elephant
          at={HOLDING}
          line="var(--foreground)"
          ground="var(--background)"
          ear="var(--logo-ear, var(--background))"
        />
      </svg>
      {children}
    </div>
  );
}

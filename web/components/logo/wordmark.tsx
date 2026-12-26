import { FINISHED, still } from "@/lib/logo-motion";
import { BEAD_COLOURS } from "@/lib/thread";
import app from "../../../app.config.json";
import { Bead } from "../bead";
import { Elephant } from "./elephant";
import { BEADS, CREAM, GREEN, ICON, LETTERS, NAME, THREAD, TWIST, WORDMARK } from "./shapes";

const apart = TWIST.length / BEADS.count;
/** Drawn and left out in turn along the string, with no stripe at its ends. */
const STRIPES = [
  [0, apart - TWIST.stripe / 2],
  ...Array.from({ length: BEADS.count - 1 }, () => [TWIST.stripe, apart - TWIST.stripe]),
  [0, TWIST.length],
].join(" ");

/**
 * The name, with a string of beads from its first o to its last. The letters take the colour of
 * the text. On a green ground leave out the icon, which would sink in.
 */
export function Wordmark({
  icon = true,
  className = "h-14",
  ...svg
}: { icon?: boolean } & React.ComponentProps<"svg">) {
  const { x, y, width, height } = icon ? WORDMARK : NAME;
  const string = { fill: "none", strokeWidth: THREAD.width } as const;
  return (
    <svg
      viewBox={`${x} ${y} ${width} ${height}`}
      role="img"
      aria-label={app.name}
      className={`shrink-0 ${className}`}
      {...svg}
    >
      {icon && (
        <g data-icon {...FINISHED.icon}>
          <rect width="100" height="100" rx={ICON.corner} fill={GREEN} />
          <Elephant at={still("calm")} line={CREAM} ground={GREEN} ear={CREAM} />
        </g>
      )}
      {LETTERS.map(({ d, mid }) => (
        <path key={mid} data-letter d={d} fill="currentColor" />
      ))}
      <path data-thread {...FINISHED.thread} {...string} stroke="var(--thread)" strokeLinecap="round" />
      <path data-thread {...FINISHED.thread} {...string} stroke="var(--twist)" strokeDasharray={STRIPES} />
      {FINISHED.beads.map((at, i) => (
        <g key={i} data-bead {...at}>
          <Bead colour={BEAD_COLOURS[i % BEAD_COLOURS.length]} strong />
        </g>
      ))}
    </svg>
  );
}

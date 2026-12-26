import { FINISHED, still } from "@/lib/logo-motion";
import app from "../../../app.config.json";
import { Elephant } from "./elephant";
import { CREAM, GREEN, ICON, LETTERS, NAME, THREAD, TWIST, WORDMARK } from "./shapes";

const apart = TWIST.length / TWIST.parts;
/** Drawn and left out in turn along the thread. */
const STRIPES = [
  [0, apart - TWIST.stripe / 2],
  ...Array.from({ length: TWIST.parts - 1 }, () => [TWIST.stripe, apart - TWIST.stripe]),
  [0, TWIST.length],
].join(" ");

/**
 * The name, with a striped thread from its first o to its last. The letters take the colour of
 * the text. On a green ground leave out the icon, which would sink in.
 */
export function Wordmark({
  icon = true,
  className = "h-14",
  ...svg
}: { icon?: boolean } & React.ComponentProps<"svg">) {
  const { x, y, width, height } = icon ? WORDMARK : NAME;
  const thread = { fill: "none", strokeWidth: THREAD.width } as const;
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
          <Elephant at={still("calm")} receiver={CREAM} ground={GREEN} />
        </g>
      )}
      {LETTERS.map(({ d, mid }) => (
        <path key={mid} data-letter d={d} fill="currentColor" />
      ))}
      <path data-thread {...FINISHED.thread} {...thread} stroke="var(--thread)" strokeLinecap="round" />
      <path data-thread {...FINISHED.thread} {...thread} stroke="var(--twist)" strokeDasharray={STRIPES} />
    </svg>
  );
}

import { still } from "@/lib/logo-motion";
import app from "../../../app.config.json";
import { Elephant } from "./elephant";
import { LETTERS, U_AT, WORDMARK } from "./shapes";

const { x, y, width, height } = WORDMARK;

/** The name with the elephant's trunk as its U. The letters take the colour of the text. */
export function Wordmark({ className = "h-10" }: { className?: string }) {
  return (
    <svg
      viewBox={`${x} ${y} ${width} ${height}`}
      role="img"
      aria-label={app.name}
      className={`shrink-0 ${className}`}
    >
      {LETTERS.map(({ d, mid }) => (
        <path key={mid} d={d} fill="currentColor" />
      ))}
      <g transform={`translate(${U_AT.x} ${U_AT.y}) scale(${U_AT.scale})`}>
        <Elephant
          at={still("calm")}
          line="currentColor"
          ground="var(--background)"
          ear="var(--logo-ear, var(--background))"
        />
      </g>
    </svg>
  );
}

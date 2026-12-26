import { hanging, still } from "@/lib/logo-motion";
import app from "../../../app.config.json";
import { Elephant } from "./elephant";
import { CREAM, GREEN, ICON, LETTERS, NAME, THREAD, WORDMARK } from "./shapes";

/**
 * The name, with a thread from its first o to its last. The letters take the colour of the text.
 * On a green ground leave out the icon, which would sink in.
 */
export function Wordmark({
  icon = true,
  className = "h-14",
  ref,
}: {
  icon?: boolean;
  className?: string;
  ref?: React.Ref<SVGSVGElement>;
}) {
  const { x, y, width, height } = icon ? WORDMARK : NAME;
  return (
    <svg
      ref={ref}
      viewBox={`${x} ${y} ${width} ${height}`}
      role="img"
      aria-label={app.name}
      className={`shrink-0 ${className}`}
    >
      {icon && (
        <g data-icon transform={`translate(${ICON.x} ${ICON.y}) scale(${ICON.scale})`}>
          <rect width="100" height="100" rx={ICON.corner} fill={GREEN} />
          <Elephant at={still("calm")} line={CREAM} ground={GREEN} ear={CREAM} />
        </g>
      )}
      {LETTERS.map(({ d, mid }) => (
        <path key={mid} data-letter d={d} fill="currentColor" />
      ))}
      <path
        data-thread
        d={hanging()}
        fill="none"
        stroke="var(--thread)"
        strokeWidth={THREAD.width}
        strokeLinecap="round"
      />
    </svg>
  );
}

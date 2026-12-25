/** The drawing behind the landing page: two cups on a string, which only work when it is tight. */

const SLACK = "M0 0 C8 133 92 133 100 0";
const TAUT = "M0 0 H100";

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

/** A cup with a name under it, for the small drawings of a call. */
export function Phone({ name, flip, className }: { name: string; flip?: boolean; className: string }) {
  return (
    <span className="relative">
      <Cup flip={flip} className={`w-16 md:w-20 ${className}`} />
      <span className="absolute inset-x-0 top-full mt-1 text-center text-lg text-muted">{name}</span>
    </span>
  );
}

/** A string running down behind a list. */
export function LongThread({ className }: { className: string }) {
  return (
    <svg
      viewBox="0 0 100 100"
      preserveAspectRatio="none"
      aria-hidden
      className={`absolute w-1.5 overflow-visible ${className}`}
    >
      <path d="M50 0 V100" className="thread-core" />
      <path d="M50 0 V100" className="thread-twist" />
    </svg>
  );
}

/** A length of string that fills the space between two things in a row. `slack` is its drop. */
export function Thread({ slack, children }: { slack?: string; children?: React.ReactNode }) {
  return (
    <span aria-hidden className="relative block h-0 min-w-0 flex-1">
      <svg
        viewBox="0 0 100 100"
        preserveAspectRatio="none"
        className={`thread absolute inset-x-0 top-0 w-full overflow-visible ${slack ?? "h-px"}`}
      >
        <path d={slack ? SLACK : TAUT} className="thread-core" />
        <path d={slack ? SLACK : TAUT} className="thread-twist" />
      </svg>
      {children}
    </span>
  );
}

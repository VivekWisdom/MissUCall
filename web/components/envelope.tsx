/** Marks a letter from home. */
export function Envelope({ small = false }: { small?: boolean }) {
  return (
    <svg
      viewBox="0 0 24 24"
      aria-hidden
      className={`${small ? "size-6" : "size-8"} shrink-0 fill-none stroke-accent stroke-2`}
    >
      <rect x="3" y="5" width="18" height="14" rx="2" />
      <polyline points="3.5 7 12 13.5 20.5 7" strokeLinejoin="round" />
    </svg>
  );
}

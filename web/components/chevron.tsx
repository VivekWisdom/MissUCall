/** Points on, or back. */
export function Chevron({ back = false }: { back?: boolean }) {
  return (
    <svg
      viewBox="0 0 24 24"
      aria-hidden
      className="size-7 shrink-0 fill-none stroke-current stroke-2"
    >
      <polyline
        points={back ? "15 5 8 12 15 19" : "9 5 16 12 9 19"}
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}

import { Chevron } from "./chevron";

/**
 * One line that opens with a tap. The browser's own `details`, so that it works with a keyboard and
 * a screen reader. What is inside stays on the page while shut, and keeps what was typed.
 */
export function Fold({
  title,
  open,
  onOpen,
  children,
}: {
  title: React.ReactNode;
  /** Open from the start, for something to be done in it. */
  open?: boolean;
  /** For something long or slow, which is drawn only once it is open. */
  onOpen?: () => void;
  children: React.ReactNode;
}) {
  return (
    <details className="group/fold border-t border-foreground/10" open={open} onToggle={(event) => event.currentTarget.open && onOpen?.()}>
      <summary className="flex min-h-14 cursor-pointer list-none items-center gap-3 py-2 focus-visible:outline-4 focus-visible:outline-foreground [&::-webkit-details-marker]:hidden">
        <h2 className="min-w-0 flex-1 text-xl font-semibold">{title}</h2>
        <span className="text-muted group-open/fold:rotate-90">
          <Chevron />
        </span>
      </summary>
      <div className="flex flex-col gap-4 pt-1 pb-4">{children}</div>
    </details>
  );
}

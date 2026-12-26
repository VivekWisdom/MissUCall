/**
 * A bead of the thread, around 0, 0. Its thin edge has the colour of the text: dark, and light on
 * green. The logo needs a stronger one, because it is small.
 */
export function Bead({ colour, strong }: { colour: string; strong?: boolean }) {
  const edge = strong ? { strokeOpacity: 0.85, strokeWidth: 2.6 } : { strokeOpacity: 0.35, strokeWidth: 2 };
  return (
    <>
      <circle r="13.5" fill={colour} stroke="var(--foreground)" {...edge} />
      <circle cx="-4" cy="-5" r="3" fill="#fff" opacity="0.7" />
    </>
  );
}

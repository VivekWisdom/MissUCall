/** Where everything on the thread goes, in a drawing 342 wide. The string runs back and forth. */

export const WIDTH = 342;
/** The beads take these in turn, also the ones in the logo. */
export const BEAD_COLOURS = ["#b8321f", "#e58a3c", "#f2b134", "#ffffff", "var(--green-bead)"];
const ROW = 78;
const TOP = 26;
const PER_ROW = 5;
const SAG = 26;
/** Where the string is tied to a cup, and where it turns. */
const TIED = 44;
const TURN = 52;

/** A bead that something hangs from. No later ones, and nothing counts down to them. */
export const CHARMS: Record<number, "marigold" | "bell" | "mango"> = {
  5: "marigold",
  10: "bell",
  25: "mango",
};

export type Point = { x: number; y: number };

export function layout(beads: number) {
  const rows = Math.max(1, Math.ceil(beads / PER_ROW));
  const y = (row: number) => TOP + row * ROW;
  const points: Point[] = [];
  let string = `M${TIED} ${y(0)}`;
  for (let row = 0; row < rows; row++) {
    const right = row % 2 === 0;
    const last = row === rows - 1;
    const [left, far] = [row === 0 ? TIED : TURN, WIDTH - (last ? TIED : TURN)];
    const [from, to] = right ? [left, far] : [WIDTH - TURN, last ? TIED : TURN];
    const [middle, low] = [(from + to) / 2, y(row) + SAG * 1.5];
    string += ` Q${middle} ${low} ${to} ${y(row)}`;
    for (let i = 0; i < PER_ROW && points.length < beads; i++) {
      const at = (i + 0.5) / PER_ROW;
      const along = (a: number, b: number, c: number) =>
        (1 - at) ** 2 * a + 2 * at * (1 - at) * b + at ** 2 * c;
      points.push({ x: along(from, middle, to), y: along(y(row), low, y(row)) });
    }
    if (!last) {
      const out = right ? WIDTH + 4 : -4;
      string += ` C${out} ${y(row) - 8} ${out} ${y(row + 1) + 6} ${to} ${y(row + 1)}`;
    }
  }
  return {
    string,
    points,
    height: y(rows - 1) + 76,
    /** The cup at the other end, which is on the left after an even number of rows. */
    theirs: { onRight: rows % 2 === 1, y: y(rows - 1) },
    mine: { y: y(0) },
  };
}

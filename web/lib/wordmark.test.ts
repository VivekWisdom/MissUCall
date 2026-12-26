import assert from "node:assert/strict";
import { test } from "node:test";
import app from "../../app.config.json" with { type: "json" };
import { BEADS, ICON, LETTERS, NAME, THREAD, TWIST, WORDMARK } from "../components/logo/shapes.ts";
import { CAUGHT, FINISHED, INTRO_SECONDS, intro } from "./logo-motion.ts";
import { BEAD_COLOURS } from "./thread.ts";

const numbers = (text: unknown) => String(text).match(/-?[\d.]+/g)!.map(Number);
const TIMES = Array.from({ length: Math.round(INTRO_SECONDS * 100) }, (_, i) => i / 100);
/** Where each bead is, and how far it reaches with its edge. Ones that don't show yet are left out. */
const beads = (now: typeof FINISHED) =>
  now.beads
    .map(({ transform }) => numbers(transform))
    .map(([x, y, scale]) => ({ x, y, r: scale * (13.5 + 1.3) }))
    .filter(({ r }) => r > 0);

test("the drawn letters are the product name", () => {
  assert.equal(LETTERS.map((letter) => letter.is).join(""), app.name);
});

test("the string hangs from the first o to the last", () => {
  const os = LETTERS.filter((letter) => letter.is === "o");
  assert.equal(THREAD.from, os[0].mid);
  assert.equal(THREAD.to, os.at(-1)!.mid);
});

test("the finished logo has a bead of each colour, clear of the letters and inside the picture", () => {
  const all = beads(FINISHED);
  assert.equal(all.length, BEADS.count);
  assert.equal(BEADS.count, BEAD_COLOURS.length);
  for (const { x, y, r } of all) {
    assert.ok(y - r > 1.53 + 2); // where the o's end
    for (const box of [NAME, WORDMARK]) {
      assert.ok(x + r < box.x + box.width && y + r < box.y + box.height);
    }
  }
  // With room for a stripe between two of them.
  all.slice(1).forEach((b, i) => assert.ok(Math.hypot(b.x - all[i].x, b.y - all[i].y) > 2 * b.r + TWIST.stripe));
  assert.ok(ICON.x >= WORDMARK.x && ICON.y >= WORDMARK.y);
});

test("the stripes are spaced for the string's real length", () => {
  const [ax, ay, bx, by, cx, cy, dx, dy] = numbers(FINISHED.thread.d);
  const at = (p: number) => {
    const [a, b, c, d] = [(1 - p) ** 3, 3 * (1 - p) ** 2 * p, 3 * (1 - p) * p * p, p ** 3];
    return [a * ax + b * bx + c * cx + d * dx, a * ay + b * by + c * cy + d * dy];
  };
  let length = 0;
  for (let i = 1; i <= 1000; i++) {
    const [[x, y], [u, v]] = [at((i - 1) / 1000), at(i / 1000)];
    length += Math.hypot(u - x, v - y);
  }
  assert.ok(Math.abs(length - TWIST.length) < 0.5, String(length));
});

test("the opening takes less than 3 seconds and ends as the finished logo", () => {
  assert.ok(INTRO_SECONDS < 3);
  const end = intro(INTRO_SECONDS);
  const same = (a: unknown, b: unknown) =>
    numbers(a).forEach((x, i) => assert.ok(Math.abs(x - numbers(b)[i]) < 0.3, `${a} and ${b}`));
  same(end.thread.d, FINISHED.thread.d);
  end.beads.forEach((bead, i) => same(bead.transform, FINISHED.beads[i].transform));
  assert.equal(FINISHED.icon.transform, `translate(${ICON.x} ${ICON.y}) scale(${ICON.scale})`);
  for (const letter of FINISHED.letters) assert.deepEqual(letter, { transform: "translate(0 0)", opacity: 1 });
});

test("the letters come first, then the string, then the beads", () => {
  for (const t of TIMES) {
    const now = intro(t);
    assert.ok(!JSON.stringify(now).match(/NaN|null/), String(t));
    if (Number(now.thread.opacity) > 0) for (const letter of now.letters) assert.equal(letter.opacity, 1);
    if (t < CAUGHT) assert.equal(beads(now).length, 0);
  }
});

test("on their way the beads touch neither each other nor a letter", () => {
  for (const t of TIMES) {
    const all = beads(intro(t));
    all.forEach(({ y, r }) => assert.ok(y - r > 1.53, `${t}`));
    all.slice(1).forEach((b, i) => assert.ok(Math.hypot(b.x - all[i].x, b.y - all[i].y) > b.r + all[i].r, `${t}`));
  }
});

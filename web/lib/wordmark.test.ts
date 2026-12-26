import assert from "node:assert/strict";
import { test } from "node:test";
import app from "../../app.config.json" with { type: "json" };
import { ICON, LETTERS, NAME, THREAD, TWIST, WORDMARK } from "../components/logo/shapes.ts";
import { CAUGHT, FINISHED, INTRO_SECONDS, intro } from "./logo-motion.ts";

const numbers = (text: unknown) => String(text).match(/-?[\d.]+/g)!.map(Number);
const TIMES = Array.from({ length: Math.round(INTRO_SECONDS * 100) }, (_, i) => i / 100);
test("the drawn letters are the product name", () => {
  assert.equal(LETTERS.map((letter) => letter.is).join(""), app.name);
});

test("the thread hangs from the first o to the last", () => {
  const os = LETTERS.filter((letter) => letter.is === "o");
  assert.equal(THREAD.from, os[0].mid);
  assert.equal(THREAD.to, os.at(-1)!.mid);
});

test("the finished thread is clear of the letters' feet and inside the picture", () => {
  const [, top, , low, , , , end] = numbers(FINISHED.thread.d);
  assert.equal(top, end);
  const half = THREAD.width / 2;
  assert.ok(top - half > 1.53); // where the o's end
  const lowest = 0.25 * top + 0.75 * low + half;
  for (const box of [NAME, WORDMARK]) assert.ok(lowest < box.y + box.height);
  assert.ok(ICON.x >= WORDMARK.x && ICON.y >= WORDMARK.y);
  assert.ok(ICON.y + 100 * ICON.scale < WORDMARK.y + WORDMARK.height);
});

test("the stripes are spaced for the thread's real length", () => {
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
    numbers(a).forEach((x, i) => assert.ok(Math.abs(x - numbers(b)[i]) < 0.2, `${a} and ${b}`));
  same(end.thread.d, FINISHED.thread.d);
  end.letters.forEach((letter, i) => same(letter.transform, FINISHED.letters[i].transform));
  assert.equal(FINISHED.icon.transform, `translate(${ICON.x} ${ICON.y}) scale(${ICON.scale})`);
  for (const letter of FINISHED.letters) assert.deepEqual(letter, { transform: "translate(0 0)", opacity: 1 });
});

test("the letters come first, then the thread, and the last o catches it", () => {
  for (const t of TIMES) {
    const now = intro(t);
    assert.ok(!JSON.stringify(now).match(/NaN|null/), String(t));
    if (Number(now.thread.opacity) > 0) for (const letter of now.letters) assert.equal(letter.opacity, 1);
    const end = numbers(now.thread.d).slice(-2);
    if (t < CAUGHT - 0.05) assert.notDeepEqual(end, [THREAD.to, THREAD.y], String(t));
    // Once caught it stays caught: it moves only with that o.
    if (t >= CAUGHT) {
      assert.equal(end[0], THREAD.to);
      const o = numbers(now.letters.at(-1)!.transform)[1];
      assert.ok(Math.abs(end[1] - THREAD.y - o) < 0.02, `${t}`);
    }
  }
});

test("swinging again starts and ends with the thread as it hangs", () => {
  assert.deepEqual(intro(CAUGHT).thread, FINISHED.thread);
  assert.ok(TIMES.some((t) => t > CAUGHT && Math.abs(numbers(intro(t).thread.d)[3] - (THREAD.y + THREAD.sag)) > 3));
});

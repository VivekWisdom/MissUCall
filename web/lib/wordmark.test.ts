import assert from "node:assert/strict";
import { test } from "node:test";
import app from "../../app.config.json" with { type: "json" };
import { ICON, LETTERS, NAME, THREAD, WORDMARK } from "../components/logo/shapes.ts";
import { hanging, INTRO_SECONDS, intro } from "./logo-motion.ts";

const numbers = (d: unknown) => String(d).match(/-?[\d.]+/g)!.map(Number);

test("the drawn letters are the product name", () => {
  assert.equal(LETTERS.map((letter) => letter.is).join(""), app.name);
});

test("the thread hangs from the first o to the last, inside the picture", () => {
  const os = LETTERS.filter((letter) => letter.is === "o");
  assert.equal(THREAD.from, os[0].mid);
  assert.equal(THREAD.to, os.at(-1)!.mid);
  // A curve like this one reaches three quarters of the way to its middle points.
  const lowest = THREAD.y + 0.75 * THREAD.sag + THREAD.width / 2;
  for (const box of [NAME, WORDMARK]) assert.ok(box.y + box.height >= lowest);
  assert.ok(ICON.x >= WORDMARK.x && ICON.y >= WORDMARK.y);
});

test("the opening takes less than 3 seconds and ends as the finished logo", () => {
  assert.ok(INTRO_SECONDS < 3);
  const [still, end] = [numbers(hanging()), numbers(intro(INTRO_SECONDS).thread.d)];
  still.forEach((at, i) => assert.ok(Math.abs(at - end[i]) < 0.3, `${at} and ${end[i]}`));
  const rest = intro(60);
  assert.equal(rest.thread.d, hanging());
  assert.equal(rest.icon.transform, `translate(${ICON.x} ${ICON.y}) scale(${ICON.scale})`);
  for (const letter of rest.letters) assert.deepEqual(letter, { transform: "translate(0 0)", opacity: 1 });
});

test("the thread drops only once every letter is there", () => {
  const first = Array.from({ length: 280 }, (_, i) => i / 100).find((t) => Number(intro(t).thread.opacity) > 0)!;
  for (const letter of intro(first).letters) assert.equal(letter.opacity, 1);
});

import assert from "node:assert/strict";
import { test } from "node:test";
import { fit, LONGEST, wrap } from "./card.ts";

const measure = (text: string, size: number) => text.length * size * 0.6;

test("nothing of the line is lost when it is wrapped", () => {
  const text = "She hid the school bell in a pot of rice, and nobody found it for a week.";
  const lines = wrap(text, 20, (part) => part.length);
  assert.equal(lines.join(" "), text);
  assert.ok(lines.every((line) => line.length <= 20));
  assert.deepEqual(wrap("one\ntwo", 20, (part) => part.length), ["one", "two"]);
});

test("a short line is large, and the longest one still fits", () => {
  const short = fit("Mango pickle on the roof.", measure);
  const long = fit("mango ".repeat(LONGEST / 6), measure);
  assert.ok(short.size > long.size);
  assert.ok(long.lines.length * long.size * 1.45 <= 1130 - 390);
});

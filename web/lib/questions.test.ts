import assert from "node:assert/strict";
import { test } from "node:test";
import { questionFor } from "./questions.ts";
import { en } from "./words/en.ts";

const nani = { id: 3, relation: "grandmother", is_adult: true };
const all = (person: Parameters<typeof questionFor>[0]) =>
  new Set(Array.from({ length: 16 }, (_, step) => questionFor(person, "2026-12-27", step, en)));

test("family and friends have their own questions", () => {
  assert.deepEqual(all(nani), new Set(Object.values(en.question.family)));
  assert.deepEqual(all({ ...nani, relation: "friend" }), new Set(Object.values(en.question.friends)));
});

test("a child is not asked about their childhood", () => {
  const asked = [...all({ id: 3, relation: "daughter", is_adult: false })];
  assert.equal(asked.length, 5);
  assert.doesNotMatch(asked.join(" "), /child|when you were|school/);
});

test("it stays the same all day and changes the next", () => {
  const on = (day: string) => questionFor(nani, day, 0, en);
  assert.equal(on("2026-12-27"), on("2026-12-27"));
  assert.notEqual(on("2026-12-27"), on("2026-12-28"));
});

test("no question touches health, money or someone who has died", () => {
  const questions = [...Object.values(en.question.family), ...Object.values(en.question.friends)];
  assert.equal(questions.length, 16);
  assert.doesNotMatch(
    questions.join(" "),
    /health|\bill\b|sick|doctor|medicine|pain|money|salary|earn|loan|cost|died|death|miss\b|late /i,
  );
});

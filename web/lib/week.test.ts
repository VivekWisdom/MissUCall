import assert from "node:assert/strict";
import { test } from "node:test";
import { type Line, type Plan, planText, questions } from "./week.ts";
import { en } from "./words/en.ts";

const line: Line = {
  person_id: 1,
  name: "Mammi",
  caller: "you",
  caller_name: "Rohan",
  ask: "song",
  date: "2026-12-28",
  time: "16:30",
  time_there: "18:00",
};
const plan: Plan = {
  id: "p",
  starts: "2026-12-27",
  ends: "2027-01-02",
  changes: [],
  lines: [line, { ...line, date: "2026-12-30", caller: "c1", caller_name: "Meera", time: null, time_there: null }],
  left_out: ["Chachu"],
};

test("no question has the same name in both lists", () => {
  const { family, friends } = en.question;
  assert.equal(Object.keys(questions(en)).length, Object.keys(family).length + Object.keys(friends).length);
});

test("the plan that is sent names the user, both clocks and one question", () => {
  const [title, first, second, ...more] = planText(plan, en).split("\n\n");
  assert.equal(title, "Who calls whom this week");
  assert.match(first, /Monday.*28.*4:30 PM \(6 PM where Mammi is\)\nRohan calls Mammi\nAsk: Which song/);
  assert.doesNotMatch(first, /\bYou call/);
  // Without a time that suits both, it says so and never invents one.
  assert.match(second, /Wednesday.*30[^:]*\nMeera calls Mammi\nAsk them what time suits\.\nAsk:/);
  assert.deepEqual(more, []); // whom it left out stays with the user
});

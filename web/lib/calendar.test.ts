import assert from "node:assert/strict";
import { test } from "node:test";
import { daysOf, type Entry, isOn, laterMonth, type Repeat } from "./calendar.ts";

const entry = (date: string, repeat: Repeat | null): Entry => ({
  person_id: 1,
  name: "Mammi",
  kind: "reminder",
  date,
  time: null,
  outside_hours: false,
  reminder: { id: 1, starts: date, note: null, repeat },
});

test("a month starts under its own weekday, Sunday first", () => {
  const december = daysOf("2026-12"); // the 1st is a Tuesday
  assert.deepEqual(december.slice(0, 3), [null, null, "2026-12-01"]);
  assert.equal(december.at(-1), "2026-12-31");
  assert.equal(daysOf("2028-02").filter(Boolean).length, 29);
  assert.equal(daysOf("2026-11")[0], "2026-11-01"); // a Sunday, so nothing comes before it
});

test("months go over the end of a year", () => {
  assert.equal(laterMonth("2026-12", 1), "2027-01");
  assert.equal(laterMonth("2026-12", 12), "2027-12");
  assert.equal(laterMonth("2027-01", -1), "2026-12");
});

test("a reminder shows on each day it repeats, and never before it starts", () => {
  const days = (repeat: Repeat | null) =>
    daysOf("2027-01").filter((day) => day && isOn(entry("2027-01-10", repeat), day));
  assert.deepEqual(days(null), ["2027-01-10"]);
  assert.deepEqual(days("weekly"), ["2027-01-10", "2027-01-17", "2027-01-24", "2027-01-31"]);
  assert.equal(days("daily").length, 22);
});

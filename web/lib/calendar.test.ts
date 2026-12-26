import assert from "node:assert/strict";
import { test } from "node:test";
import {
  daysOf,
  type Entry,
  isOn,
  laterMonth,
  MONTHS_AHEAD,
  MONTHS_BACK,
  type Repeat,
  toShow,
  weekFrom,
  weekOf,
  WEEKS_AHEAD,
  WEEKS_BACK,
} from "./calendar.ts";

const entry = (date: string, repeat: Repeat | null): Entry => ({
  person_id: 1,
  name: "Mammi",
  kind: "reminder",
  date,
  time: null,
  outside_hours: false,
  ask_time: false,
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

test("a week begins today, and the weeks cover every day of the months", () => {
  assert.equal(weekFrom("2026-12-26", 0)[6], "2027-01-01");
  assert.equal(weekOf("2027-01-02", "2026-12-26"), 1);
  assert.equal(weekOf("2026-12-25", "2026-12-26"), -1);
  for (const today of ["2026-12-31", "2027-01-01", "2027-07-31", "2028-02-01"]) {
    const month = today.slice(0, 7);
    const first = daysOf(laterMonth(month, -MONTHS_BACK)).find((date) => date !== null)!;
    const last = daysOf(laterMonth(month, MONTHS_AHEAD)).at(-1)!;
    assert.ok(weekOf(first, today) >= -WEEKS_BACK, today);
    assert.ok(weekOf(last, today) <= WEEKS_AHEAD, today);
  }
});

test("a reminder shows on each day it repeats, and never before it starts", () => {
  const days = (repeat: Repeat | null) =>
    daysOf("2027-01").filter((day) => day && isOn(entry("2027-01-10", repeat), day));
  assert.deepEqual(days(null), ["2027-01-10"]);
  assert.deepEqual(days("weekly"), ["2027-01-10", "2027-01-17", "2027-01-24", "2027-01-31"]);
  assert.equal(days("daily").length, 22);
});

test("a good day to talk is not offered when someone else has that turn", () => {
  const good = (date: string): Entry => ({ ...entry(date, null), kind: "suggested", reminder: null });
  const call = {
    circle_id: 1,
    person_id: 1,
    name: "Mammi",
    caller_name: "Kavya",
    ask: "",
    date: "2026-12-27",
    time: null,
    time_there: null,
    their_day: "2026-12-27",
  };
  const mine = entry("2026-12-27", null); // the user's own reminder always stays
  const ahead = [good("2026-12-27"), good("2026-12-28"), mine];
  assert.deepEqual(toShow({ ahead, talked: [], planned: [call] }), [good("2026-12-28"), mine]);
  assert.equal(toShow({ ahead, talked: [], planned: [{ ...call, person_id: 2 }] }).length, 3);
});

import assert from "node:assert/strict";
import { test } from "node:test";
import { inOrder } from "./order.ts";
import type { Person } from "./people.ts";

const one = (name: string, more: Partial<Person>) =>
  ({
    name,
    is_practice: false,
    stopped: false,
    may_have_stopped: false,
    consent_at: "2026-01-01",
    days_since: 1,
    ...more,
  }) as Person;

test("those who need the user come first, then the longest without a talk", () => {
  const list = [
    one("practice", { is_practice: true, consent_at: null }),
    one("lately", { days_since: 2 }),
    one("stopped", { stopped: true, days_since: 90 }),
    one("long ago", { days_since: 40 }),
    one("never", { days_since: null }),
    one("not asked", { consent_at: null, days_since: null }),
    one("may have stopped", { may_have_stopped: true, days_since: 3 }),
  ];
  assert.deepEqual(
    inOrder(list).map((person) => person.name),
    ["not asked", "may have stopped", "never", "long ago", "lately", "stopped", "practice"],
  );
});

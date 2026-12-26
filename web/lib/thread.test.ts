import assert from "node:assert/strict";
import { test } from "node:test";
import { CHARMS, layout, WIDTH } from "./thread.ts";

test("every bead has its own place inside the drawing, at any number", () => {
  for (const beads of [0, 1, 5, 6, 10, 11, 25, 60]) {
    const { points, height } = layout(beads);
    assert.equal(points.length, beads);
    for (const { x, y } of points) assert.ok(x > 50 && x < WIDTH - 50 && y > 10 && y < height - 20);
    for (const [i, a] of points.entries()) {
      for (const b of points.slice(i + 1)) assert.ok(Math.hypot(a.x - b.x, a.y - b.y) > 40);
    }
  }
});

test("a new bead never moves the ones already in the same row", () => {
  assert.deepEqual(layout(13).points.slice(0, 12), layout(12).points);
});

test("the other cup is where the string ends", () => {
  assert.equal(layout(5).theirs.onRight, true);
  assert.equal(layout(6).theirs.onRight, false);
  assert.equal(layout(11).theirs.onRight, true);
});

test("charms hang at 5, 10 and 25 only", () => {
  assert.deepEqual(Object.keys(CHARMS), ["5", "10", "25"]);
});

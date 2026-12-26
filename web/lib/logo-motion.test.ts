import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { AMBER, CREAM, EAR, EAR_AT, EAR_COLOUR, HEAD, RECEIVER } from "../components/logo/shapes.ts";
import { HOLDING, type LogoState, type Pose, pose, still } from "./logo-motion.ts";

const STATES: LogoState[] = ["calm", "ringing", "hello", "join", "company", "together", "goodbye", "welcome"];
const numbers = (text: unknown) => String(text).match(/-?[\d.]+/g)!.map(Number);
const times = (from: number, to: number) => Array.from({ length: Math.round((to - from) * 50) }, (_, i) => from + i / 50);
/** Below the picture, and not drawn either. */
const gone = (now: Pose) => now.elephant.opacity === 0 && numbers(now.elephant.transform)[1] >= 90;
const LOWEST_CREAM = -16 + 46; // where the ear's cream is when it is empty

test("the elephant is gone once the AI has left the call, from whatever came before", () => {
  for (const before of STATES) {
    for (const t of times(before === "together" ? 0 : 0.4, 12)) assert.ok(gone(pose("together", before, t)), `${before} ${t}`);
    const end = pose("together", before, 12);
    assert.deepEqual([end.trunk.fill, end.phone2.transform !== "translate(51.5 34) scale(0)"], [CREAM, true]);
  }
});

test("with less motion he is gone at once, and there while the AI is", () => {
  for (const state of STATES) assert.equal(gone(still(state)), state === "together", state);
  assert.equal(still("together").trunk.fill, CREAM);
  assert.equal(still("together").phone2.transform, "translate(51.5 34) scale(0.76)");
});

test("the trunk is his, in amber, until he has ducked out", () => {
  for (const before of STATES.filter((state) => state !== "together")) {
    for (const t of times(0, 0.4)) assert.equal(pose("together", before, t).trunk.fill, AMBER);
    // When he comes back it is amber again before he shows.
    for (const t of times(0, 3)) {
      const back = pose(before, "together", t);
      if (Number(back.elephant.opacity) > 0) assert.equal(back.trunk.fill, AMBER, `${before} ${t}`);
    }
  }
});

test("only the time left to join fills the ear", () => {
  for (const state of STATES) {
    for (const t of times(0, 9)) {
      const { y } = pose(state, "calm", t, 0.6).earLevel;
      if (state === "join" && t > 0.4) assert.equal(y, 2.4);
      else if (state !== "join") assert.equal(y, LOWEST_CREAM, `${state} ${t}`);
    }
  }
  assert.deepEqual([1, 0.5, 0].map((left) => still("join", left).earLevel.y), [-16, 7, LOWEST_CREAM]);
  // No part of the ear reaches below that.
  const [ys, shape] = [[] as number[], numbers(EAR)];
  for (let i = 2; i + 5 < shape.length; i += 6) {
    const [a, b, c, d] = [shape[i - 1], shape[i + 1], shape[i + 3], shape[i + 5]];
    for (let p = 0; p <= 1; p += 0.05) ys.push((1 - p) ** 3 * a + 3 * (1 - p) ** 2 * p * b + 3 * (1 - p) * p * p * c + p ** 3 * d);
  }
  assert.ok(Math.max(...ys) < LOWEST_CREAM);
});

test("a wave moves the tip by at most 3, so the receiver doesn't hit his face", () => {
  const [x] = numbers(still("calm").phone.transform);
  for (const state of ["goodbye", "welcome"] as const) {
    for (const t of times(0, 9)) assert.ok(Math.abs(numbers(pose(state, state, t).phone.transform)[0] - x) <= 3);
  }
});

test("on the landing page he holds the thread at 17", () => {
  const [, y] = numbers(HOLDING.phone.transform);
  assert.ok(Math.abs(y - 4.5 * RECEIVER.scale - 17) < 0.05);
});

test("a voice is never drawn in the colour of the trunk it travels on", () => {
  for (const state of STATES) {
    for (const t of times(0, 6)) {
      const { voice, trunk } = pose(state, "company", t);
      if (Number(voice.opacity) > 0.02) assert.notEqual(voice.stroke, trunk.fill, `${state} ${t}`);
    }
  }
});

test("the icon files show the same elephant as the call screens", () => {
  const calm = still("calm");
  for (const file of ["app/icon.svg", "../brand/icon.svg", "../brand/wordmark.svg"]) {
    const drawn = readFileSync(file, "utf8");
    for (const part of [
      `<circle cx="${HEAD.cx}" cy="${HEAD.cy}" r="${HEAD.r}" fill="${AMBER}"`,
      `d="${calm.trunk.d}" fill="${AMBER}"`,
      `translate(${EAR_AT.x} ${EAR_AT.y})`,
      `d="${EAR}" fill="${EAR_COLOUR}"`,
      `transform="${calm.phone.transform}"`,
      `d="${RECEIVER.handle}"`,
    ]) assert.ok(drawn.includes(part), `${part.slice(0, 60)} in ${file}`);
  }
});

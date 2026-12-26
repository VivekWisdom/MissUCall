import assert from "node:assert/strict";
import { beforeEach, test } from "node:test";
import { forgetGreeting, greeted, greeting, signingIn } from "./greeting.ts";
import { pose, still } from "./logo-motion.ts";

const kept = new Map<string, string>();
const storage = {
  getItem: (key: string) => kept.get(key) ?? null,
  setItem: (key: string, value: string) => void kept.set(key, value),
  removeItem: (key: string) => void kept.delete(key),
};

beforeEach(() => {
  kept.clear();
  Object.assign(globalThis, { sessionStorage: storage });
});

test("the elephant waves once each time the app is opened", () => {
  assert.equal(greeting(false), "opened");
  greeted();
  assert.equal(greeting(false), "still");
});

test("whoever comes back from Google is welcomed, also if they were greeted before", () => {
  greeted();
  signingIn();
  assert.equal(greeting(true), "signed-in");
  greeted();
  assert.equal(greeting(true), "still");
});

test("pressing Cancel at Google is no sign-in", () => {
  signingIn();
  assert.equal(greeting(false), "opened");
});

test("whoever comes after a sign-out is greeted too", () => {
  greeted();
  forgetGreeting();
  assert.equal(greeting(false), "opened");
});

test("a browser that keeps nothing still greets", () => {
  Object.defineProperty(globalThis, "sessionStorage", {
    configurable: true,
    get: () => {
      throw new Error("blocked");
    },
  });
  signingIn();
  greeted();
  assert.equal(greeting(true), "opened");
  Object.defineProperty(globalThis, "sessionStorage", { configurable: true, writable: true, value: storage });
});

test("the wave starts with the elephant out of sight, and ends as the logo at rest", () => {
  const start = pose("welcome", "welcome", 0);
  assert.equal(start.elephant.transform, "translate(0 90)");
  assert.notEqual(pose("welcome", "welcome", 1.2).phone.transform, still("calm").phone.transform);
  assert.deepEqual(pose("welcome", "welcome", 12), still("calm"));
});

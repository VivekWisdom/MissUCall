import assert from "node:assert/strict";
import { test } from "node:test";
import { cameTooLate, readRing } from "./ring.ts";

const push = {
  serverCallId: "call-1",
  caller: { displayName: "Rohan" },
  metadata: { language: "ta", expiresAt: "2026-12-26T10:00:45.123456+00:00" },
};
const at = (time: string) => Date.parse(`2026-12-26T${time}Z`);

test("a ring is read", () => {
  const ring = readRing(push);
  assert.deepEqual([ring?.callId, ring?.userName, ring?.language], ["call-1", "Rohan", "ta"]);
});

test("whatever isn't one of our rings is refused", () => {
  assert.equal(readRing(null), null);
  assert.equal(readRing({ ...push, serverCallId: "" }), null);
  assert.equal(readRing({ ...push, caller: {} }), null);
  assert.equal(readRing({ ...push, metadata: undefined }), null);
  assert.equal(readRing({ ...push, metadata: { ...push.metadata, language: "xx" } }), null);
  assert.equal(readRing({ ...push, metadata: { ...push.metadata, expiresAt: "soon" } }), null);
  assert.equal(readRing({ ...push, metadata: { language: "ta" } }), null);
});

test("an expired ring is known by when the phone began to ring", () => {
  const ring = readRing(push);
  assert.ok(ring);
  assert.equal(cameTooLate(ring, at("10:00:30")), false);
  assert.equal(cameTooLate(ring, at("10:00:46")), true);
});

test("who rings is told by the kind, and a missing one is the AI's call", () => {
  const kind = (value: unknown) =>
    readRing({ ...push, metadata: { ...push.metadata, kind: value } })?.kind;
  assert.equal(readRing(push)?.kind, "call");
  assert.deepEqual(["call", "direct", "help"].map(kind), ["call", "direct", "help"]);
  assert.equal(kind("sales"), undefined);
});

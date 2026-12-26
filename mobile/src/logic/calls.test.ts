import assert from "node:assert/strict";
import { test } from "node:test";
import { type Access, Refused } from "./api.ts";
import { type LineEvents, makeCalls, type PhoneEvents } from "./calls.ts";

const access: Access = { url: "wss://example.com", token: "t" };
const settle = () => new Promise((resolve) => setImmediate(resolve));
const now = Date.parse("2026-12-26T10:00:00Z");
const push = {
  serverCallId: "call-1",
  caller: { displayName: "Rohan" },
  metadata: { language: "hi", expiresAt: "2026-12-26T10:00:45+00:00" },
};

function setUp({ paired = true, answer = async () => access } = {}) {
  const did: string[] = [];
  let events!: PhoneEvents;
  let room!: LineEvents;
  const note = async (...what: unknown[]) => void did.push(what.join(" "));
  const calls = makeCalls({
    isPaired: async () => paired,
    server: {
      answer: (id) => (note("answer", id), answer()),
      withoutAi: async (id) => (await note("without ai", id), null),
    },
    join: async (_, listener) => {
      room = listener;
      return { leave: () => note("leave"), setMuted: (on) => note("microphone", !on) };
    },
    phone: {
      listen: (listener) => void (events = listener),
      answer: (id) => note("pick up", id),
      callBack: async () => "p2",
      connected: (id, request) => note("connected", id, request),
      hangUp: async (id) => events.onOver(id),
      over: (id, why) => note("over", id, why),
      setMuted: async (_, on) => events.onMuted(on),
      setSpeaker: (on) => events.onSpeaker(on),
    },
  });
  return { calls, did, phone: events, room: () => room };
}

test("a ring, an answer, a talk and a goodbye", async () => {
  const { calls, did, phone, room } = setUp();
  phone.onRing("p1", push, now);
  await settle();
  assert.equal(calls.now()?.phase, "ringing");
  assert.deepEqual(did, []); // nothing is asked of the server before they pick up
  phone.onAnswered("p1", push, "r1");
  await settle();
  assert.deepEqual(did, ["answer call-1", "connected p1 r1"]);
  room().onAudio();
  assert.equal(calls.now()?.phase, "live");
  room().onEnd();
  assert.equal(calls.now()?.phase, "ended");
  assert.deepEqual(did.slice(2), ["leave", "over p1 remoteEnded"]);
});

test("a ring is dropped if it expired, isn't ours, or this phone is connected to nobody", async () => {
  for (const { paired, details, at } of [
    { paired: true, details: push, at: now + 60_000 },
    { paired: true, details: { ...push, metadata: {} }, at: now },
    { paired: true, details: null, at: now },
    { paired: false, details: push, at: now },
  ]) {
    const { calls, did, phone } = setUp({ paired });
    phone.onRing("p1", details, at);
    await settle();
    assert.equal(calls.now(), null);
    assert.deepEqual(did, ["over p1 failed"]);
  }
});

test("a call answered before the app had started still connects", async () => {
  const { calls, did, phone } = setUp();
  phone.onAnswered("p1", push, "r1");
  await settle();
  // The ring itself is told late, and changes nothing.
  phone.onRing("p1", push, now);
  await settle();
  assert.equal(calls.now()?.phase, "connecting");
  assert.deepEqual(did, ["answer call-1", "connected p1 r1"]);
});

test("a phone that is connected to nobody never reaches the server", async () => {
  const { calls, did, phone } = setUp({ paired: false });
  phone.onAnswered("p1", push, "r1");
  await settle();
  assert.equal(calls.now()?.phase, "failed");
  assert.deepEqual(did, ["over p1 failed"]);
});

test("the server's refusal ends the phone's own call too", async () => {
  const { calls, did, phone } = setUp({
    answer: async () => {
      throw new Refused(409, "stopped");
    },
  });
  phone.onAnswered("p1", push, "r1");
  await settle();
  assert.equal(calls.now()?.phase, "stopped");
  assert.deepEqual(did, ["answer call-1", "over p1 failed"]);
});

test("hanging up while it connects never opens the microphone", async () => {
  let let_in!: (access: Access) => void;
  const { calls, did, phone, room } = setUp({
    answer: () => new Promise((resolve) => (let_in = resolve)),
  });
  phone.onAnswered("p1", push, "r1");
  await settle();
  calls.hangUp();
  let_in(access);
  await settle();
  assert.equal(room(), undefined);
  assert.deepEqual(did, ["answer call-1"]);
  assert.equal(calls.now()?.phase, "ended");
});

test("hanging up leaves the room, and what the room says later is ignored", async () => {
  const { calls, did, phone, room } = setUp();
  phone.onAnswered("p1", push, "r1");
  await settle();
  calls.hangUp();
  assert.equal(did.at(-1), "leave");
  room().onAudio();
  room().onEnd();
  assert.equal(calls.now()?.phase, "ended");
  assert.equal(did.at(-1), "leave");
});

test("mute goes through the phone, so that both screens agree", async () => {
  const { calls, did, phone } = setUp();
  phone.onAnswered("p1", push, "r1");
  await settle();
  calls.setMuted(true);
  assert.equal(calls.now()?.muted, true);
  assert.equal(did.at(-1), "microphone false");
  calls.setMuted(false);
  assert.equal(did.at(-1), "microphone true");
});

test("talking again uses the same call", async () => {
  const { calls, did, phone, room } = setUp();
  phone.onAnswered("p1", push, "r1");
  await settle();
  room().onEnd();
  calls.talkAgain();
  phone.onCallingBack("p2");
  await settle();
  assert.deepEqual(did.slice(-2), ["answer call-1", "connected p2 "]);
});

test("not now ends the ring and shows nothing", async () => {
  const { calls, phone } = setUp();
  phone.onRing("p1", push, now);
  await settle();
  calls.hangUp();
  await settle();
  assert.equal(calls.now(), null);
});

test("a ring declined at once doesn't come up afterwards", async () => {
  const { calls, phone } = setUp();
  phone.onRing("p1", push, now);
  phone.onOver("p1");
  await settle();
  assert.equal(calls.now(), null);
});

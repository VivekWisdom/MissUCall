import assert from "node:assert/strict";
import { test } from "node:test";
import { CALL_PAGE } from "../../../web/lib/to-them.ts";
import { wordsFor } from "../words.ts";
import { Refused } from "./api.ts";
import { type Call, type CallEvent, next, view, whyNot } from "./call.ts";
import type { Ring } from "./ring.ts";

const ring: Ring = { callId: "1", userName: "Rohan", language: "en", expiresAt: 0, kind: "call" };
const web = CALL_PAGE.en;
const t = wordsFor("en");
const after = (...events: CallEvent[]) =>
  events.reduce(next, next(null, { type: "ring", ring })) as Call;
const live = (state: string, outcome?: string): CallEvent[] => [
  { type: "answered" },
  { type: "audio" },
  { type: "status", status: { state, outcome } },
];
const over: CallEvent = { type: "over", phase: "ended" };

test("ringing, then connecting, then live", () => {
  assert.equal(view(after(), t).title, web.ready);
  assert.equal(view(after(), t).controls, "answer");
  assert.equal(view(after({ type: "answered" }), t).title, web.connecting);
  assert.equal(view(after(...live("opening")), t).title, web.live);
  assert.equal(view(after(...live("opening")), t).controls, "inCall");
});

test("the screen says whether an AI is on the line until the call ends", () => {
  assert.equal(view(after(), t).note, web.aiWillTalk);
  assert.equal(view(after(...live("companion")), t).note, web.aiWillTalk);
  const together = after(...live("connected"));
  assert.equal(view(together, t).title, web.bothOnLine);
  assert.equal(view(together, t).note, web.aiIsLeaving);
  assert.equal(view(together, t).logo, "company");
  const alone = next(together, { type: "ai", here: false }) as Call;
  assert.equal(view(alone, t).note, web.aiHasLeft);
  assert.equal(view(alone, t).logo, "together");
  assert.equal(view(next(alone, over) as Call, t).note, null);
});

test("while translating, the AI stays and can be sent away", () => {
  const seen = view(after(...live("translating"), { type: "caption", text: "Hello" }), t);
  assert.equal(seen.note, web.aiIsTranslating);
  assert.equal(seen.caption, "Hello");
  assert.equal(seen.translating, true);
});

test("an emergency shows 112 and nothing else, during the call and after it", () => {
  for (const events of [live("companion", "emergency"), [...live("ended", "emergency"), over]]) {
    const seen = view(after(...events), t);
    assert.equal(seen.title, web.callNow112);
    assert.deepEqual(
      [seen.emergency, seen.logo, seen.note, seen.canTalkAgain],
      [true, null, null, false],
    );
  }
});

test("after a stop there is no way to talk again", () => {
  for (const call of [
    after(...live("ended", "stopped"), over),
    after({ type: "answered" }, { type: "over", phase: "stopped" }),
  ]) {
    assert.equal(view(call, t).title, t.stopped);
    assert.equal(view(call, t).canTalkAgain, false);
  }
});

test("each reason for not connecting has its own words", () => {
  const failed = (phase: Call["phase"]) => view(after({ type: "answered" }, { type: "over", phase }), t);
  assert.deepEqual([failed("busy").title, failed("busy").canTalkAgain], [web.busy, true]);
  assert.deepEqual([failed("usedUp").title, failed("usedUp").canTalkAgain], [t.usedUp, false]);
  assert.deepEqual([failed("failed").title, failed("failed").canTalkAgain], [web.failed, true]);
  assert.deepEqual([failed("blocked").title, failed("blocked").canTalkAgain], [web.blocked, true]);
  assert.equal(view(after(...live("connected"), over), t).title, web.ended);
});

test("the server's answer decides the reason", () => {
  assert.equal(whyNot(new Refused(409, "stopped")), "stopped");
  // Too late in the day is not "never again".
  assert.equal(whyNot(new Refused(409, "outside_hours")), "failed");
  assert.equal(whyNot(new Refused(429, "busy")), "busy");
  assert.equal(whyNot(new Refused(429, "visitor_limit")), "usedUp");
  assert.equal(whyNot(new Refused(404, "expired")), "failed");
  assert.equal(whyNot({ name: "SecurityError" }), "blocked");
  assert.equal(whyNot({ name: "NotAllowedError" }), "blocked");
  assert.equal(whyNot(new TypeError("offline")), "failed");
});

test("a ring nobody answered leaves nothing on the screen", () => {
  assert.equal(next(after(), over), null);
});

test("a second ring doesn't touch a call, and talking again starts clean", () => {
  const talking = after(...live("connected"), { type: "muted", on: true });
  assert.equal(next(talking, { type: "ring", ring: { ...ring, callId: "2" } }), talking);
  const again = next(next(talking, over), { type: "answered" });
  assert.deepEqual([again?.muted, again?.status, again?.aiHere], [false, null, true]);
});

/** Another account's ring, or one for help, from the ring on. */
const from = (kind: Ring["kind"], ...events: CallEvent[]) =>
  events.reduce(next, next(null, { type: "ring", ring: { ...ring, kind } })) as Call;
const talking: CallEvent[] = [{ type: "answered" }, { type: "audio" }];

test("between two accounts no AI is spoken of or drawn", () => {
  for (const call of [from("direct"), from("direct", talking[0]), from("direct", ...talking)]) {
    assert.equal(view(call, t).note, null);
    assert.equal(view(call, t).logo, "together");
  }
  assert.equal(view(from("direct", ...talking), t).title, web.bothOnLine);
  assert.equal(view(from("direct", ...talking, over), t).canTalkAgain, false);
});

test("should an AI be in that room after all, the screen says so", () => {
  const call = from("direct", ...talking, { type: "ai", here: true });
  assert.equal(view(call, t).note, web.aiWillTalk);
  assert.equal(view(call, t).logo, "company");
});

test("a ring for help says whose, and hides the logo", () => {
  assert.equal(view(from("help"), t).title, "Rohan may need help");
  assert.equal(view(from("help"), t).logo, null);
  assert.equal(view(from("help", ...talking), t).title, web.bothOnLine);
  // Nobody to join, as after a call from an ordinary phone: say what to do instead.
  const gone = view(from("help", { type: "answered" }, { type: "over", phase: "ended" }), t);
  assert.equal(gone.title, "Rohan may need help");
  assert.equal(gone.note, t.ringThem);
  assert.equal(view(from("help", ...talking, over), t).logo, null);
});

test("a ring that is gone when answered has simply ended", () => {
  for (const status of [404, 409, 410]) {
    assert.equal(whyNot(new Refused(status, null), "direct"), "ended");
    assert.equal(whyNot(new Refused(status, null)), "failed");
  }
  assert.equal(whyNot(new Refused(409, "stopped"), "direct"), "stopped");
});

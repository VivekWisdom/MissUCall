import assert from "node:assert/strict";
import { test } from "node:test";
import type { Paired } from "../services/types.ts";
import { Refused, serverAt } from "./api.ts";
import { mayRing, pair, problemWith, refresh, stop, unpair } from "./pairing.ts";

const them = { user_name: "Rohan", person_name: "Mammi", language: "hi" } as const;
const paired: Paired = { ...them, token: "old", stopped: false };

/** A server that answers as told, and what was asked of it. */
function setUp(answers: Record<string, [number, unknown]>, saved: Paired | null = null) {
  const asked: string[] = [];
  const sent: { headers: Record<string, string>; body: unknown }[] = [];
  const server = serverAt("https://example.com", (async (url: string, init: RequestInit) => {
    const what = `${init.method} ${url.replace("https://example.com", "")}`;
    asked.push(what);
    sent.push({
      headers: init.headers as Record<string, string>,
      body: init.body ? JSON.parse(String(init.body)) : undefined,
    });
    const answer = answers[what];
    if (!answer) throw new TypeError("offline");
    const [status, body] = answer;
    return new Response(status === 204 ? null : JSON.stringify(body), { status });
  }) as typeof fetch);
  const kept = { now: saved };
  const needs = {
    server,
    platform: "ios" as const,
    askToRing: async () => void asked.push("asked to ring"),
    pushToken: async (): Promise<string | null> => "push",
    saved: {
      read: async () => kept.now,
      write: async (next: Paired | null) => void (kept.now = next),
    },
  };
  return { needs, asked, sent, kept };
}

const PAIR = "POST /api/app/pair";
const DEVICE = "/api/app/device";

test("agreeing sends exactly what was agreed with the server, and keeps the token", async () => {
  const { needs, asked, sent, kept } = setUp({ [PAIR]: [200, { ...them, device_token: "new" }] });
  await pair("code", needs);
  assert.deepEqual(asked, ["asked to ring", PAIR]);
  assert.deepEqual(sent[0].body, { code: "code", platform: "ios", push_token: "push", agreed: true });
  assert.deepEqual(kept.now, { ...them, token: "new", stopped: false });
});

test("a phone that can't get pushes isn't connected, and uses up no link", async () => {
  const { needs, asked, kept } = setUp({});
  await assert.rejects(pair("code", { ...needs, pushToken: async () => null }));
  assert.deepEqual([asked, kept.now], [["asked to ring"], null]);
});

test("a new link lets go of the one before, but only once it worked", async () => {
  const worked = setUp(
    { [PAIR]: [200, { ...them, device_token: "new" }], [`DELETE ${DEVICE}`]: [204, null] },
    paired,
  );
  await pair("code", worked.needs);
  assert.deepEqual(worked.asked.at(-1), `DELETE ${DEVICE}`);
  assert.equal(worked.sent.at(-1)?.headers.Authorization, "Bearer old");
  assert.equal(worked.kept.now?.token, "new");

  const failed = setUp({ [PAIR]: [404, { detail: "expired" }] }, paired);
  await assert.rejects(pair("code", failed.needs));
  assert.equal(failed.kept.now, paired);
});

test("a used link, a stop and a lost connection are told apart", () => {
  assert.equal(problemWith(new Refused(404, "expired")), "badLink");
  assert.equal(problemWith(new Refused(409, "stopped")), "stopped");
  assert.equal(problemWith(new TypeError("offline")), "failed");
});

test("stop is shown only once the server has it", async () => {
  const worked = setUp({ "POST /api/app/stop": [204, null] }, paired);
  assert.equal((await stop(paired, worked.needs)).stopped, true);
  assert.equal(worked.kept.now?.stopped, true);
  const offline = setUp({}, paired);
  await assert.rejects(stop(paired, offline.needs));
  assert.equal(offline.kept.now?.stopped, false);
});

test("the phone is forgotten only once the server has forgotten it", async () => {
  for (const status of [204, 401]) {
    const { needs, kept } = setUp({ [`DELETE ${DEVICE}`]: [status, null] }, paired);
    await unpair(paired, needs);
    assert.equal(kept.now, null);
  }
  const offline = setUp({}, paired);
  await assert.rejects(unpair(paired, offline.needs));
  assert.equal(offline.kept.now, paired);
});

test("at each start the server decides, and being offline changes nothing", async () => {
  const stopped = setUp({ [`GET ${DEVICE}`]: [200, { ...them, stopped: true }] }, paired);
  assert.equal((await refresh(paired, stopped.needs))?.stopped, true);
  const gone = setUp({ [`GET ${DEVICE}`]: [401, null] }, paired);
  assert.equal(await refresh(paired, gone.needs), null);
  assert.equal(gone.kept.now, null);
  const offline = setUp({}, paired);
  assert.equal(await refresh(paired, offline.needs), paired);
});

test("The AI rings only a paired person who hasn't said stop, the rest only someone signed in", async () => {
  const phone = (saved: Paired | null, deviceToken: string | null) => ({
    saved: { read: async () => saved, write: async () => undefined },
    account: { read: async () => ({ language: null, deviceToken }), write: async () => undefined },
  });
  assert.equal(await mayRing("call", phone(paired, null)), true);
  assert.equal(await mayRing("call", phone(null, "mine")), false);
  assert.equal(await mayRing("call", phone({ ...paired, stopped: true }, "mine")), false);
  for (const kind of ["direct", "help"] as const) {
    assert.equal(await mayRing(kind, phone(null, "mine")), true);
    assert.equal(await mayRing(kind, phone(paired, null)), false);
  }
});

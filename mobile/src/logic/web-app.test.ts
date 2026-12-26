import assert from "node:assert/strict";
import { test } from "node:test";
import { type Account, webApp } from "./web-app.ts";

const SITE = "https://example.com";
const HASH = "a".repeat(43);
const settle = () => new Promise((resolve) => setImmediate(resolve));

function setUp() {
  const scripts: string[] = [];
  const did: string[] = [];
  const kept: { account: Account | null; verifier: string | null } = {
    account: null,
    verifier: null,
  };
  const bridge = webApp({
    site: SITE,
    platform: "android",
    account: {
      read: async () => kept.account,
      write: async (next) => void (kept.account = next),
    },
    verifier: {
      read: async () => kept.verifier,
      write: async (next) => void (kept.verifier = next),
    },
    run: (script) => void scripts.push(script),
    open: (url) => void did.push(`open ${url}`),
    share: (text) => void did.push(`share ${text}`),
    pickContacts: async () => [{ name: "Asha", phone: "+910000000000" }],
    pushToken: async () => (did.push("asked to ring"), "push"),
  });
  const page = (message: object, url = `${SITE}/`) =>
    bridge.message(JSON.stringify(message), url);
  /** The messages handed to the page so far. */
  const told = () =>
    scripts.flatMap((script) => {
      const detail = script.match(/detail: (\{.*\}) \}\)\); true;$/)?.[1];
      return detail ? [JSON.parse(detail)] : [];
    });
  return { bridge, page, told, scripts, did, kept };
}

const ready = (signed_in: boolean) => ({ type: "ready", signed_in, language: "ta" });
const pkce = { type: "pkce", verifier: HASH, challenge: "b".repeat(43) };

test("signing in opens the phone's browser and hands the code back once", async () => {
  const { bridge, page, told, scripts, did, kept } = setUp();
  await page(ready(false));
  await page({ type: "sign-in", language: "ta" });
  assert.match(scripts.at(-1)!, /getRandomValues/);
  await page(pkce);
  assert.equal(kept.verifier, HASH);
  assert.deepEqual(did, [`open ${SITE}/api/sign-in?app=${"b".repeat(43)}&language=ta`]);
  await bridge.signedIn("code-1");
  await bridge.signedIn("code-2");
  assert.deepEqual(told(), [{ type: "signed-in", code: "code-1", verifier: HASH }]);
  assert.equal(kept.verifier, null);
});

test("a secret nobody asked for is not taken", async () => {
  const { page, did, kept } = setUp();
  await page(pkce);
  assert.equal(kept.verifier, null);
  await page({ type: "sign-in", language: "ta" });
  await page(pkce);
  await page({ ...pkce, verifier: "c".repeat(43) });
  assert.equal(kept.verifier, HASH);
  assert.equal(did.length, 1);
});

test("a code that comes back before the page is there waits for it", async () => {
  const { bridge, page, told, kept } = setUp();
  kept.verifier = HASH; // the phone closed the app while the browser was open
  await bridge.signedIn("code-1");
  assert.deepEqual(told(), []);
  await page(ready(false));
  assert.deepEqual(told(), [{ type: "signed-in", code: "code-1", verifier: HASH }]);
});

test("only a signed-in page is given the push token, and its device token is kept", async () => {
  const { bridge, page, told, did, kept } = setUp();
  await page(ready(false));
  bridge.newPushToken("early");
  assert.deepEqual([told(), did], [[], []]);
  await page(ready(true));
  assert.deepEqual(told(), [{ type: "push-token", platform: "android", token: "push" }]);
  await page({ type: "device", token: "device-1" });
  assert.deepEqual(kept.account, { language: "ta", deviceToken: "device-1" });
  bridge.newPushToken("changed");
  assert.equal(told().at(-1).token, "changed");
  await page({ type: "signed-out" });
  assert.deepEqual(kept.account, { language: "ta", deviceToken: null });
  bridge.newPushToken("after");
  await settle();
  assert.equal(told().length, 2);
});

test("contacts and sharing", async () => {
  const { page, told, did } = setUp();
  await page({ type: "pick-contacts" });
  assert.deepEqual(told(), [{ type: "contacts", people: [{ name: "Asha", phone: "+910000000000" }] }]);
  await page({ type: "share", text: "hello" });
  assert.deepEqual(did, ["share hello"]);
});

test("another site can ask for nothing", async () => {
  const { page, told, scripts, did, kept } = setUp();
  for (const message of [ready(true), { type: "pick-contacts" }, { type: "device", token: "x" }]) {
    await page(message, "https://elsewhere.example/");
  }
  assert.deepEqual([told(), scripts, did, kept.account], [[], [], [], null]);
});

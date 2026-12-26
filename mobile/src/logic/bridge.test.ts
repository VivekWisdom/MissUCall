import assert from "node:assert/strict";
import { createHash, webcrypto } from "node:crypto";
import { test } from "node:test";
import { fromPage, pkceScript, toPage, whereTo } from "./bridge.ts";

const SITE = "https://example.com";
const read = (message: unknown, url = `${SITE}/ring`) =>
  fromPage(typeof message === "string" ? message : JSON.stringify(message), url, SITE);
const HASH = "a".repeat(43);

test("the agreed messages are read", () => {
  for (const message of [
    { type: "ready", signed_in: true, language: "ta" },
    { type: "sign-in", language: "hi" },
    { type: "device", token: "abc.DEF-123" },
    { type: "signed-out" },
    { type: "pick-contacts" },
    { type: "share", text: "Come and join me" },
    { type: "pkce", verifier: HASH, challenge: HASH },
  ]) {
    assert.deepEqual(read(message), message);
  }
});

test("anything malformed or unknown is dropped", () => {
  for (const message of [
    "",
    "not json",
    "null",
    "42",
    {},
    { type: "open-file" },
    { type: "ready", signed_in: "yes", language: "ta" },
    { type: "ready", signed_in: true, language: "xx" },
    { type: "sign-in" },
    { type: "device", token: "" },
    { type: "device", token: "a b" },
    { type: "device", token: 5 },
    { type: "share", text: "  " },
    { type: "pkce", verifier: "short", challenge: HASH },
    { type: "share", text: "x".repeat(9000) },
  ]) {
    assert.equal(read(message), null, JSON.stringify(message).slice(0, 60));
  }
});

test("only our own site is heard", () => {
  const message = { type: "signed-out" };
  for (const url of [
    "https://elsewhere.example/ring",
    "https://example.com.elsewhere.example/",
    "https://example.com@elsewhere.example/",
    "http://example.com/",
    "about:blank",
    "data:text/html,hi",
    "",
  ]) {
    assert.equal(read(message, url), null, url);
  }
  assert.deepEqual(read(message, SITE), message);
  // Another address of the same website is another origin, so it is not heard either.
  assert.equal(read(message, "https://www.example.com/ring"), null);
});

test("what is told to the page is handed over only on our site", () => {
  const got: unknown[] = [];
  const run = (origin: string) =>
    new Function("location", "window", "CustomEvent", toPage({ type: "signed-in", code: 'c"\u2028', verifier: "v" }, SITE))(
      { origin },
      { dispatchEvent: (event: unknown) => got.push(event) },
      class {
        detail: unknown;
        constructor(_: string, init: { detail: unknown }) {
          this.detail = init.detail;
        }
      },
    );
  run("https://elsewhere.example");
  assert.equal(got.length, 0);
  run(SITE);
  assert.deepEqual((got[0] as { detail: unknown }).detail, {
    type: "signed-in",
    code: 'c"\u2028',
    verifier: "v",
  });
});

test("the sign-in secret is new each time, and the challenge is its SHA-256", async () => {
  const make = (origin: string) =>
    new Promise<string | null>((resolve) => {
      new Function("location", "window", "crypto", pkceScript(SITE))(
        { origin },
        { ReactNativeWebView: { postMessage: resolve } },
        webcrypto,
      );
      setTimeout(() => resolve(null), 100);
    });
  assert.equal(await make("https://elsewhere.example"), null);
  const [one, two] = [await make(SITE), await make(SITE)];
  const { verifier, challenge } = read(one!) as { verifier: string; challenge: string };
  assert.equal(Buffer.from(verifier, "base64url").length, 32);
  assert.equal(challenge, createHash("sha256").update(verifier).digest("base64url"));
  assert.notEqual(one, two);
});

test("our site is shown here, other addresses in the phone's apps, the rest nowhere", () => {
  const where = (url: string) => whereTo(url, SITE);
  assert.equal(where(`${SITE}/calendar?x=1`), "inside");
  assert.equal(where("about:blank"), "inside");
  assert.equal(where(`${SITE}/api/sign-in`), "sign-in");
  for (const url of [
    "https://wa.me/?text=hi",
    "https://accounts.google.com/o/oauth2/auth",
    "tel:112",
    "sms:?body=hi",
    "mailto:someone@example.com",
    "http://example.com/",
  ]) {
    assert.equal(where(url), "outside", url);
  }
  for (const url of ["file:///etc/hosts", "javascript:alert(1)", "intent://x#Intent;end", "content://x"]) {
    assert.equal(where(url), "nowhere", url);
  }
});

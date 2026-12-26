import assert from "node:assert/strict";
import { afterEach, test } from "node:test";
import { inPhoneApp, read, tellApp } from "./phone-app.ts";

const page = globalThis as { ReactNativeWebView?: { postMessage: (text: string) => void } };

afterEach(() => {
  delete page.ReactNativeWebView;
});

test("a normal browser is not the app, and nothing is sent", () => {
  assert.equal(inPhoneApp(), false);
  tellApp({ type: "pick-contacts" });
});

test("the app gets plain messages", () => {
  const sent: string[] = [];
  page.ReactNativeWebView = { postMessage: (message) => sent.push(message) };
  tellApp({ type: "ready", signed_in: true, language: "ta" });
  assert.deepEqual(JSON.parse(sent[0]), { type: "ready", signed_in: true, language: "ta" });
});

test("only whole messages that we know are heard", () => {
  const good = { type: "signed-in", code: "a", verifier: "b" };
  assert.deepEqual(read({ ...good, extra: 1 }), good);
  const token = { type: "push-token", platform: "android", token: "x" };
  assert.deepEqual(read(token), token);
  for (const wrong of [
    null,
    "signed-in",
    { type: "signed-in", code: "a" },
    { type: "push-token", platform: "windows", token: "x" },
    { type: "push-token", platform: "ios", token: 5 },
    { type: "contacts", people: "all" },
    { type: "delete-everything" },
  ]) {
    assert.equal(read(wrong), null);
  }
});

test("contacts without a name are left out, and nothing else about them is kept", () => {
  const people = [{ name: "Meena", phone: "1", email: "x" }, { name: "" }, null, { name: "Ravi" }];
  assert.deepEqual(read({ type: "contacts", people }), {
    type: "contacts",
    people: [
      { name: "Meena", phone: "1" },
      { name: "Ravi", phone: "" },
    ],
  });
});

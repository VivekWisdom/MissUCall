import assert from "node:assert/strict";
import { test } from "node:test";
import { canPickContacts, pickContacts, tidy } from "./contacts.ts";

const DIDI = { name: "Didi", phone: "00000 00001" };

test("nameless and repeated contacts are left out", () => {
  const twice = [DIDI, { ...DIDI, name: " Didi " }, { name: " ", phone: "1" }];
  assert.deepEqual(tidy(twice), [DIDI]);
  assert.equal(tidy([DIDI, { ...DIDI, phone: "2" }]).length, 2); // two people with one name
});

test("without a picker nothing is offered", () => {
  assert.equal(canPickContacts(), false);
});

test("in the app, only its answer to our question is heard", () => {
  const sent: string[] = [];
  const window = new EventTarget();
  Object.assign(globalThis, {
    window,
    ReactNativeWebView: { postMessage: (message: string) => sent.push(message) },
  });
  const heard: unknown[] = [];
  const answer = () =>
    window.dispatchEvent(
      new CustomEvent("phone-app", { detail: { type: "contacts", people: [DIDI] } }),
    );
  answer(); // nobody asked
  pickContacts((people) => heard.push(people));
  assert.deepEqual(sent, ['{"type":"pick-contacts"}']);
  answer();
  answer();
  assert.deepEqual(heard, [[DIDI]]);
});
